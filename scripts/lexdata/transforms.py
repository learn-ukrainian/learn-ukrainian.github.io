"""Transform registry and content-addressed L1 transform digests (design r3 §6.1).

``l1_transform_digest[source]`` is the SHA-256 of the canonical JSON of that
source's transform manifest. Every component lists the modules that implement
it; each module enters the manifest by the SHA-256 of its source bytes, so a
changed module changes the digest even when nobody bumps its declared version.
``undeclared_imports`` scans every registered module with ``ast`` and reports a
project import that is not registered in the same manifest, so an undeclared
dependency cannot escape the digest. Imports inside ``main`` or under
``if __name__ == "__main__"`` are that file's command-line entry. The L1 build
loads adapter factories and does not run those entries, so their imports are
not transform dependencies. The build refuses to run while an undeclared
import exists.

Slices register here, in reviewed changes: parsers in ``PARSERS``, list
grammars in ``LIST_GRAMMARS`` and sources in ``SOURCES``. F registers none; the Ohoiko slice registers four.
"""

from __future__ import annotations

import ast
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

from lu_machinery.common.repo_root import machinery_path

from scripts.lexdata import case_signal, normalize, records, rights, rule_tables, schema, stress
from scripts.lexdata.canonical import sha256_canonical, sha256_file
from scripts.lexdata.derive import ROW_SHA256_FIELDS
from scripts.lexicon.runner.ulif_dictua_parse import ULIF_FORMS_PARSER_VERSION

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_PACKAGES = ("scripts", "tests")
TRANSFORM_MANIFEST_VERSION = "1"


class TransformRegistryError(RuntimeError):
    """The registry is incomplete: an unknown id or an undeclared dependency."""


@dataclass(frozen=True)
class ParserSpec:
    parser_id: str
    version: str
    modules: tuple[str, ...]
    repair_proposers: tuple[str, ...] = ()


@dataclass(frozen=True)
class ListGrammarSpec:
    grammar_id: str
    version: str
    modules: tuple[str, ...]


@dataclass(frozen=True)
class SourceSpec:
    """One registered lexdata source. ``adapter`` is ``"module.path:factory"``."""

    source_id: str
    parser_id: str
    rights_class: str
    rights_register_ids: tuple[str, ...] = ()
    list_grammar: str | None = None
    adapter: str | None = None
    expected_units: int | None = None
    kind: Literal["l1", "lookup"] = "l1"


@dataclass(frozen=True)
class NormalizerBinding:
    """The normalizer a build or reader runs with (production or a test binding)."""

    impl: Callable[[str], normalize.Normalized]
    version: str
    modules: tuple[str, ...]
    vectors: str
    contents: Callable[[], Mapping[str, Any]]


PRODUCTION_NORMALIZER = NormalizerBinding(
    impl=normalize.normalize_span,
    version=normalize.NORMALIZER_VERSION,
    modules=("scripts/lexdata/normalize.py",),
    vectors="scripts/lexdata/normalization_vectors.json",
    contents=normalize.table_contents,
)

# Slice (a)/(b): Ohoiko 1000 words / 500 verbs, Oho! A1 Словничок, ULP lesson notes. One module
# holds all four adapters, so they share the project modules imported while that module loads.
# The enrichment CLI's ``main`` imports the lexicon manifest loader, and that loader imports
# Atlas word-card certification. Neither runs when an adapter factory is loaded, so those
# product modules are not part of this transform.
_OHOIKO_PARSER_MODULES = (
    "scripts/lexicon/import_ohoiko_vocab.py",
    "scripts/lexicon/oho_workbook_glossary_parse.py",
    "scripts/lexicon/ohoiko_quality_enrichment.py",
    "scripts/lexicon/lemma_normalization.py",
    "lu_machinery/common/repo_root.py",
    "lu_machinery/lib/readonly_sqlite.py",
)
_OHOIKO_REPAIR_PROPOSERS = ("scripts/lexicon/ulp_glossary_parse.py",)  # repair_ukrainian, join_split_stress
_OHOIKO_SOURCE_IDS = ("ohoiko_1000_words", "ohoiko_500_verbs", "oho_a1_workbook_glossary", "ulp_lesson_notes")

_ULIF_VESUM_LOOKUP_MODULES = (
    "scripts/lexdata/lookup_ulif_vesum.py",
    "scripts/lexicon/runner/ulif_dictua_parse.py",
    "scripts/lexicon/ulif_raw_cache.py",
)
_DICTIONARY_LOOKUP_MODULES = (
    "scripts/lexdata/lookup_dictionaries.py",
    *_ULIF_VESUM_LOOKUP_MODULES,
    "scripts/wiki/sum20_official.py",
)

LOOKUP_PARSERS: Mapping[str, ParserSpec] = MappingProxyType({
    "ulif": ParserSpec("ulif", ULIF_FORMS_PARSER_VERSION, _ULIF_VESUM_LOOKUP_MODULES),
    "vesum": ParserSpec("vesum", "vesum-lookup-v1", _ULIF_VESUM_LOOKUP_MODULES),
    "puls": ParserSpec("puls", "puls-lookup-v1", _ULIF_VESUM_LOOKUP_MODULES),
    "vts": ParserSpec("vts", "vts-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "sum20": ParserSpec("sum20", "sum20-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "sum20_mirror": ParserSpec("sum20_mirror", "sum20-mirror-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "esum": ParserSpec("esum", "esum-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "grinchenko": ParserSpec("grinchenko", "grinchenko-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "atlas": ParserSpec("atlas", "atlas-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "wiktionary": ParserSpec("wiktionary", "wiktionary-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "dmklinger": ParserSpec("dmklinger", "dmklinger-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
    "slovnyk": ParserSpec("slovnyk", "slovnyk-lookup-v1", _DICTIONARY_LOOKUP_MODULES),
})

PARSERS: Mapping[str, ParserSpec] = MappingProxyType({
    **{
        parser_id: ParserSpec(parser_id, "1", _OHOIKO_PARSER_MODULES, _OHOIKO_REPAIR_PROPOSERS)
        for parser_id in _OHOIKO_SOURCE_IDS
    },
    **LOOKUP_PARSERS,
})
LIST_GRAMMARS: Mapping[str, ListGrammarSpec] = MappingProxyType({
    "ohoiko_eq": ListGrammarSpec("ohoiko_eq", "1", ("scripts/lexicon/ulp_glossary_parse.py",)),
    "oho_line": ListGrammarSpec("oho_line", "1", ("scripts/lexicon/oho_workbook_glossary_parse.py",)),
})
OHOIKO_SOURCES: Mapping[str, SourceSpec] = MappingProxyType({
    source_id: SourceSpec(source_id, source_id, "owned_cite_only", ("ulp_private",), grammar,
                          f"scripts.lexicon.import_ohoiko_vocab:{factory}", expected)
    for source_id, grammar, factory, expected in (
        ("ohoiko_1000_words", "ohoiko_eq", "Words1000Adapter", 1000),
        ("ohoiko_500_verbs", "ohoiko_eq", "Verbs500Adapter", 500),
        ("oho_a1_workbook_glossary", "oho_line", "OhoWorkbookAdapter", 17),
        ("ulp_lesson_notes", "ohoiko_eq", "UlpAdapter", 240),
    )
})
LOOKUP_SOURCES: Mapping[str, SourceSpec] = MappingProxyType({
    "ulif": SourceSpec("ulif", "ulif", "reference_cite", ("ulif",), None,
                       "scripts.lexdata.lookup_ulif_vesum:UlifLookupAdapter", None, kind="lookup"),
    "vesum": SourceSpec("vesum", "vesum", "open_licence", ("vesum",), None,
                        "scripts.lexdata.lookup_ulif_vesum:VesumLookupAdapter", None, kind="lookup"),
    "puls": SourceSpec("puls", "puls", "reference_cite", ("puls",), None,
                       "scripts.lexdata.lookup_ulif_vesum:PulsLookupAdapter", None, kind="lookup"),
    "vts": SourceSpec("vts", "vts", "reference_cite", ("vts_busel_slovnyk_me",), None,
                      "scripts.lexdata.lookup_dictionaries:VtsLookupAdapter", None, kind="lookup"),
    "sum20": SourceSpec("sum20", "sum20", "reference_cite", ("sum20",), None,
                        "scripts.lexdata.lookup_dictionaries:Sum20LookupAdapter", None, kind="lookup"),
    "sum20_mirror": SourceSpec("sum20_mirror", "sum20_mirror", "reference_cite", ("sum20_slovnyk_mirror",), None,
                               "scripts.lexdata.lookup_dictionaries:Sum20MirrorLookupAdapter", None, kind="lookup"),
    "esum": SourceSpec("esum", "esum", "reference_cite", ("esum",), None,
                       "scripts.lexdata.lookup_dictionaries:EsumLookupAdapter", None, kind="lookup"),
    "grinchenko": SourceSpec("grinchenko", "grinchenko", "public_domain", ("grinchenko",), None,
                             "scripts.lexdata.lookup_dictionaries:GrinchenkoLookupAdapter", None, kind="lookup"),
    "atlas": SourceSpec("atlas", "atlas", "course_authored", ("course_authored",), None,
                        "scripts.lexdata.lookup_dictionaries:AtlasLookupAdapter", None, kind="lookup"),
    "wiktionary": SourceSpec("wiktionary", "wiktionary", "open_licence", ("wiktionary",), None,
                             "scripts.lexdata.lookup_dictionaries:WiktionaryLookupAdapter", None, kind="lookup"),
    "dmklinger": SourceSpec("dmklinger", "dmklinger", "open_licence", ("dmklinger",), None,
                            "scripts.lexdata.lookup_dictionaries:DmklingerLookupAdapter", None, kind="lookup"),
    "slovnyk": SourceSpec("slovnyk", "slovnyk", "reference_cite",
                          ("slovnyk_me", "synonyms_dictionary", "frazeolohichnyi"), None,
                          "scripts.lexdata.lookup_dictionaries:SlovnykLookupAdapter", None, kind="lookup"),
})
SOURCES: Mapping[str, SourceSpec] = MappingProxyType({**OHOIKO_SOURCES, **LOOKUP_SOURCES})


@dataclass(frozen=True)
class TransformBinding:
    """Everything a digest depends on. Tests bind a temp root, sources or a normalizer."""

    normalizer: NormalizerBinding = PRODUCTION_NORMALIZER
    parsers: Mapping[str, ParserSpec] = field(default_factory=lambda: PARSERS)
    list_grammars: Mapping[str, ListGrammarSpec] = field(default_factory=lambda: LIST_GRAMMARS)
    sources: Mapping[str, SourceSpec] = field(default_factory=lambda: SOURCES)
    repo_root: Path = REPO_ROOT


DEFAULT_BINDING = TransformBinding()


def _module_entry(root: Path, rel: str) -> dict[str, str]:
    path = machinery_path(rel.removeprefix("lu_machinery/")) if rel.startswith("lu_machinery/") else root / rel
    try:
        return {"path": rel, "sha256": sha256_file(path)}
    except OSError as exc:
        raise TransformRegistryError(f"registered module unreadable: {rel} ({type(exc).__name__})") from exc


def _component(root: Path, version: str, modules: tuple[str, ...], contents: Mapping[str, Any] | None = None,
               data_files: tuple[str, ...] = ()) -> dict[str, Any]:
    return {
        "version": version,
        "modules": [_module_entry(root, rel) for rel in sorted(modules)],
        "data_files": [_module_entry(root, rel) for rel in sorted(data_files)],
        "contents_sha256": sha256_canonical(dict(contents or {})),
    }


def normalizer_manifest(binding: TransformBinding = DEFAULT_BINDING) -> dict[str, Any]:
    """Components that turn a query string into keys and ``case_signal`` (§6.3)."""
    root, norm = binding.repo_root, binding.normalizer
    return {
        "normalizer": _component(root, norm.version, norm.modules,
                                 {"unidata_version": unicodedata.unidata_version, **dict(norm.contents())},
                                 (norm.vectors,)),
        "case_signal": _component(root, case_signal.CASE_SIGNAL_VERSION, ("scripts/lexdata/case_signal.py",),
                                  {"values": sorted(case_signal.CASE_SIGNALS)}),
        "stress": _component(root, stress.STRESS_POLICY_VERSION, ("scripts/lexdata/stress.py",),
                             stress.policy_contents()),
    }


def normalizer_digest(binding: TransformBinding = DEFAULT_BINDING) -> str:
    return sha256_canonical(normalizer_manifest(binding))


def _shared_components(binding: TransformBinding) -> dict[str, Any]:
    root = binding.repo_root
    return {
        **normalizer_manifest(binding),
        "rule_tables": _component(root, rule_tables.RULE_TABLES_VERSION, ("scripts/lexdata/rule_tables.py",),
                                  rule_tables.table_contents()),
        "schema": _component(root, schema.L1_SCHEMA_VERSION, ("scripts/lexdata/schema.py",),
                             schema.schema_contents()),
        "records": _component(root, records.RECORDS_INTERFACE_VERSION, ("scripts/lexdata/records.py",)),
        "derivation": _component(root, TRANSFORM_MANIFEST_VERSION,
                                 ("scripts/lexdata/derive.py", "scripts/lexdata/canonical.py",
                                  "scripts/lexdata/rights.py"),
                                 {"row_sha256_fields": list(ROW_SHA256_FIELDS)}),
    }


def excluded_phase1_source(source_id: str) -> bool:
    return source_id.lower() in schema.PHASE1_EXCLUDED_SOURCES


def source_spec(source_id: str, binding: TransformBinding = DEFAULT_BINDING) -> SourceSpec:
    try:
        return binding.sources[source_id]
    except KeyError:
        raise TransformRegistryError(f"source {source_id!r} is not registered in transforms.SOURCES") from None


def transform_manifest(source_id: str, binding: TransformBinding = DEFAULT_BINDING) -> dict[str, Any]:
    spec = source_spec(source_id, binding)
    try:
        parser = binding.parsers[spec.parser_id]
    except KeyError:
        raise TransformRegistryError(f"parser {spec.parser_id!r} is not registered") from None
    root = binding.repo_root
    grammar: dict[str, Any] | None = None
    if spec.list_grammar is not None:
        try:
            grammar_spec = binding.list_grammars[spec.list_grammar]
        except KeyError:
            raise TransformRegistryError(f"list grammar {spec.list_grammar!r} is not registered") from None
        grammar = {"grammar_id": grammar_spec.grammar_id,
                   **_component(root, grammar_spec.version, grammar_spec.modules)}
    return {
        "manifest_version": TRANSFORM_MANIFEST_VERSION,
        "source_id": source_id,
        **_shared_components(binding),
        "parser": {"parser_id": parser.parser_id,
                   **_component(root, parser.version, parser.modules + parser.repair_proposers)},
        "list_grammar": grammar,
        "rights": _component(root, "1", (), rights.rights_contents(root, spec.rights_class,
                                                                    spec.rights_register_ids)),
    }


def transform_digest(source_id: str, binding: TransformBinding = DEFAULT_BINDING) -> str:
    return sha256_canonical(transform_manifest(source_id, binding))


def _manifest_modules(manifest: Mapping[str, Any]) -> set[str]:
    found: set[str] = set()
    for value in manifest.values():
        if isinstance(value, Mapping):
            found.update(entry["path"] for entry in value.get("modules", ()))
    return found


def _resolve_import(root: Path, name: str) -> str | None:
    parts = name.split(".")
    if parts[0] not in PROJECT_PACKAGES:
        return None
    base = root.joinpath(*parts)
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.is_file():
            return candidate.relative_to(root).as_posix()
    return None


def _is_cli_entrypoint(node: ast.AST) -> bool:
    """A ``main`` function or ``if __name__ == "__main__"`` block.

    Those entries are how the file is run as a command. The L1 build never calls
    them: it loads the adapter factory. Imports that exist only there must not
    pull product modules into the transform digest.
    """
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "main":
        return True
    if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
        return False
    test = node.test
    if len(test.ops) != 1 or len(test.comparators) != 1:
        return False
    compared = test.comparators[0]
    return (
        isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and isinstance(test.ops[0], ast.Eq)
        and isinstance(compared, ast.Constant)
        and compared.value == "__main__"
    )


def module_imports(root: Path, rel: str) -> set[str]:
    """Project modules imported by one module (absolute and relative imports).

    Command-line entries are omitted; see ``_is_cli_entrypoint``.
    """
    path = machinery_path(rel.removeprefix("lu_machinery/")) if rel.startswith("lu_machinery/") else root / rel
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
    package = rel.rsplit("/", 1)[0].replace("/", ".")
    found: set[str] = set()

    def walk(node: ast.AST) -> None:
        if _is_cli_entrypoint(node):
            return
        if isinstance(node, ast.Import):
            found.update(path for alias in node.names if (path := _resolve_import(root, alias.name)))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                anchor = package.split(".")[: len(package.split(".")) - (node.level - 1)]
                module = ".".join([*anchor, *([node.module] if node.module else [])])
            else:
                module = node.module or ""
            for alias in node.names:
                # ``from pkg import name``: the submodule when one exists, else the package.
                path = _resolve_import(root, f"{module}.{alias.name}") or _resolve_import(root, module)
                if path:
                    found.add(path)
        for child in ast.iter_child_nodes(node):
            walk(child)

    walk(tree)
    found.discard(rel)
    # A package __init__ that holds only a docstring carries no transform code.
    return {path for path in found if not path.endswith("__init__.py") or _is_code(root / path)}


def _is_code(path: Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)) for node in tree.body)


def undeclared_imports(binding: TransformBinding = DEFAULT_BINDING) -> dict[str, list[str]]:
    """Per manifest (``shared`` and each source), registered modules' unregistered imports."""
    manifests: dict[str, Mapping[str, Any]] = {"shared": _shared_components(binding)}
    for source_id in binding.sources:
        manifests[source_id] = transform_manifest(source_id, binding)
    problems: dict[str, list[str]] = {}
    for name, manifest in manifests.items():
        declared = _manifest_modules(manifest)
        missing = sorted({f"{module} imports {dep}" for module in declared
                          for dep in module_imports(binding.repo_root, module) if dep not in declared})
        if missing:
            problems[name] = missing
    return problems


def assert_registry_closed(binding: TransformBinding = DEFAULT_BINDING) -> None:
    problems = undeclared_imports(binding)
    if problems:
        raise TransformRegistryError(f"undeclared transform dependencies: {problems}")
