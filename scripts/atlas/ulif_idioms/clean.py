"""Clean and structure ULIF and 2003 phraseology texts without loss or invention.

Handles:
- Lingvo DSL control markup in ``sources.db:frazeolohichnyi``:
  ``[']X[/']`` / ``{[']}X{[/']}`` stress marks -> ``X`` + U+0301,
  ``≤...≥`` -> ``[...]`` (the 2003 print/ULIF optional-component / editorial brackets),
  ``{{</fras>}}``, ``<ID>...</ID>``, ``<fna>...</fna>``, ``<fras>``, ``<frases>``, ``|``,
  and embedded ``{{...}}`` homonym-article separators.
- ULIF ``div.p_cl`` HTML: strips tags cleanly, collapses ULIF's occasional doubled
  combining acute (``\\u0301\\u0301`` -> ``\\u0301``), preserves stress and text verbatim.
- Structural segmentation into ``headword_formula``, ``grammar_note``, numbered
  ``senses`` (each with ``sense``, optional ``grammar_note``, and ``examples``
  with ``text`` and ``author`` separated).
- Hard guard rejecting forbidden sources (old Atlas articles, СУМ-11, Russian sources).
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Any

ACUTE = "\u0301"

ULIF_SOURCE_ID = "ulif"
ULIF_CITATION = (
    "«Словники України online», Український мовно-інформаційний фонд НАН України, "
    "https://lcorp.ulif.org.ua/dictua/"
)
FRAZ_2003_SOURCE_ID = "frazeolohichnyi_2003"
FRAZ_2003_CITATION = (
    "Словник фразеологізмів української мови / уклад. В. М. Білоноженко та ін.; "
    "відп. ред. В. О. Винник. Київ: Наукова думка, 2003. ISBN 966-00-0797-3 "
    "(співавтор УМІФ НАН України)."
)

# Forbidden source guard (Requirement 6: no old Atlas articles, no СУМ-11, no Russian sources).
ALLOWED_SOURCE_IDS = frozenset({ULIF_SOURCE_ID, FRAZ_2003_SOURCE_ID})
FORBIDDEN_SOURCE_PATTERNS = re.compile(
    r"(?:СУМ|SUM)[-_‐‑‒–— ]?11|sum\.in\.ua|slovnyk\.me/dict/sum/"
    r"|atlas\.db|article_payloads|old_article|wiktionary_ru|gramota\.ru|dal\.|ozhegov|ushakov",
    re.IGNORECASE,
)

# Control marks that must NEVER remain in cleaned text.
RESIDUAL_CONTROL_RE = re.compile(r"['\]\[]?\[/?'\]|<ID>|<fna>|<fras>|<frases>|</ID>|</fna>|</fras>|</frases>|\{\{|\}\}|[≤≥|]")

_STRESS_DSL_RE = re.compile(r"\{?\['\]\}?([^\[\]{}])\{?\[/'\]\}?")
_XML_TAG_RE = re.compile(r"<ID>.*?</ID>|<[^>]+>|\|", re.DOTALL)
_SUB_ARTICLE_SEP_RE = re.compile(r"\{\{.*?\}\}", re.DOTALL)
_MULTI_ACUTE_RE = re.compile(r"\u0301+")
_MULTI_SPACE_RE = re.compile(r"\s+")

# Abbreviations that are ONLY non-terminal before lowercase text or another abbreviation,
# NEVER before a numbered sense ("1.") or an uppercase definition sentence ("Ні за яких...").
_REGISTER_OR_ENDING_ABBREVS = frozenset({
    "ін", "под", "розм", "книжн", "жарт", "діал", "заст", "зневажл", "лайл",
    "несхв", "ірон", "фам", "вульг", "поет", "уроч", "знев", "осудл", "ритор",
    "філос", "іст", "міфол", "бібл", "церк", "спец", "мед", "муз", "військ",
    "мор", "спорт", "техн", "юр", "запереч", "одн", "мн", "безос", "наказ",
    "мин", "теп", "майб", "інф", "інфін", "док", "недок", "відм", "знах", "род",
    "дав", "ор", "місц", "дод", "перен", "рідк", "зменш", "пестл", "згруб",
    "підсил", "евфем", "канц", "публ", "офіц", "етн", "фольк", "арх", "обл",
    "жарг", "прост", "дієсл", "ім", "прикм", "присл", "прийм", "спол", "част",
    "займ", "числ", "виг", "тощо", "інш", "словосп", "словоспол", "перев",
})

# Abbreviations that stay non-terminal even before uppercase (initials, "т." in "т.ін.", "сл.", "Укр.").
_STRICT_NON_TERMINAL_ABBREVS = frozenset({
    "т", "сл", "протил", "нар", "укр", "рос", "лат", "гр", "фр", "нім", "англ",
    "пол", "ст", "р", "рр", "м", "с", "тв", "вид", "пор", "див", "напр", "с.-г",
})

# Register and grammar markers that begin a grammar/style note inside a headword or sense.
# Trailing periods are optional because ``_find_sentence_end`` strips the terminal period of head_block.
_REGISTER_NOTE_START_RE = re.compile(
    r",\s*(?=(?:зі\s+сл\.|зі\s+словосп\.|з\s+(?:дієсл|ім|прикм|присл|числ|займ|інфін|інф|прийм)\.?|"
    r"перев\.?|розм\.?|книжн\.?|жарт\.?|діал\.?|заст\.?|грубо|зневажл\.?|лайл\.?|несхв\.?|ірон\.?|"
    r"фам\.?|вульг\.?|нар\.-поет\.?|уроч\.?|поет\.?|безос\.?|рідко|рідше|частіше|осудл\.?|знев\.?|"
    r"ритор\.?|бібл\.?|церк\.?|міфол\.?|спец\.?|іст\.?|жарг\.?|евфем\.?|прост\.?|фольк\.?|у\s+знач\.|"
    r"із\s+запереч\.?|перен\.?|підсил\.?|згруб\.?|зменш\.?|пестл\.?|у\s+формі|у\s+ролі|"
    r"тільки\s+(?:док|недок|наказ|мин|теп|майб|в|у|зі|з|одн|мн)|лише\s+|іноді\s+|звичайно|при\s+зверт\.?|"
    r"у\s+відповідь))|"
    r"\s+(?=(?:і\s+без\s+додатка|без\s+додатка|зі\s+сл\.|зі\s+словосп\.|"
    r"з\s+(?:дієсл|ім|прикм|присл|інфін|інф|прийм)\.?))",
    re.IGNORECASE,
)

# Valency pronouns ONLY count as grammar notes when they form the TRAILING tail of a headword clause
# (possibly followed by more valency pronouns, "і без додатка", or register labels — NEVER followed
# by ordinary idiom words like "не розминеться").
_VALENCY_PRONOUNS = (
    r"хто|що|кого|чого|кому|чому|ким|чим|"
    r"чий|чия|чиє|чиї|чию|чийого|чиєї|чиїх|чиєму|чиїй|чиїм|чиїми|"
    r"який|яка|яке|які|яку|якого|якої|якому|яким|яких|"
    r"де|куди|звідки|коли|як|собі"
)
_VALENCY_PREPS = (
    r"у|в|до|від|од|на|з|із|зі|про|за|під|над|перед|між|для|по|при|через|проти|серед|коло|біля|заради|навколо|без"
)
# «і без додатка» is read as «і», then «без додатка»; listing it whole too makes backtracking exponential.
_TRAILING_VALENCY_START_RE = re.compile(
    rf"\s+("
    rf"(?:(?:{_VALENCY_PREPS})(?:\s*\([^()]*\))?\s+)?"
    rf"(?:{_VALENCY_PRONOUNS})"
    rf"(?:[\s,/()—–-]+(?:"
    rf"без\s+додатка|рідше|перев\.?|частіше|і\s+т\.?\s*ін\.?|і\s+под\.?|"
    rf"{_VALENCY_PREPS}|{_VALENCY_PRONOUNS}|і|та|або|чи|й|"
    rf"зі\s+сл\.|зі\s+словосп\.|з\s+(?:дієсл|ім|прикм|присл|інфін|інф|прийм)\.?|"
    rf"розм\.?|книжн\.?|жарт\.?|діал\.?|заст\.?|грубо|зневажл\.?|лайл\.?|несхв\.?|ірон\.?|фам\.?|"
    rf"вульг\.?|нар\.-поет\.?|уроч\.?|поет\.?|безос\.?|рідко|осудл\.?|знев\.?|із\s+запереч\.?|перен\.?"
    rf"))*)$",
    re.IGNORECASE,
)

# Leading sense-level grammar/valency/register starter right after "1." / "2.".
_SENSE_GRAMMAR_STARTER_RE = re.compile(
    rf"^(?![а-яіїє]+-небудь)(?:(?:також\s+)?(?:(?:{_VALENCY_PREPS})(?:\s*\([^()]*\))?\s+)?"
    rf"(?:{_VALENCY_PRONOUNS}|якими|чиєю)(?:[\s,/().—–-]|$)|"
    r"(?:також,?\s+)?(?:(?:зі?|із)\s+(?:сл|словосп(?:ол)?)\.|з\s+(?:дієсл|ім|прикм|присл|інфін|інф|прийм)\.)|"
    r"перев\.|перен\.|фольк\.|у\s+наказ\.|розм\.|книжн\.|жарт\.|діал\.|заст\.|грубо|зневажл\.|лайл\.|несхв\.|ірон\.|"
    r"фам\.|вульг\.|нар\.-поет\.|уроч\.|поет\.|безос\.|рідко|рідше|часто|частіше|осудл\.|знев\.|"
    r"у\s+знач\.|із\s+запереч\.|у\s+формі|тільки\s|"
    r"лише\s+(?:знах|род|дав|ор|місц|док|недок|наказ|в|у|зі|з|одн|мн)|"
    r"іноді\s+(?:жарт|ірон|розм|зневажл|книжн|перен|діал|заст)|"
    r"і\s+без\s+додатка|без\s+додатка)",
)

# Author citation at the end of an example: "(М. Стельмах)", "(Панас Мирний)", "(Укр. пісні)", "(З газети)", "(І. Нечуй-Левицький)".
_EXAMPLE_END_RE = re.compile(
    r"\(([^()]{2,90})\)\s*(?:[.;]|$)",
)

# Recognizes an author/source citation parenthetical vs an ordinary inline parenthetical inside a quote.
_AUTHOR_CITE_RE = re.compile(
    r"^(?:"
    r"[А-ЯІЇЄҐ]\.\s*(?:[А-ЯІЇЄҐ]\.\s*)?[А-ЯІЇЄҐ][а-яіїєґ'’ʼ-]+(?:-[А-ЯІЇЄҐ][а-яіїєґ'’ʼ-]+)*"  # І. Франко, І. Нечуй-Левицький
    r"|(?:Панас|Леся|Марко|Остап|Іван|Тарас|Григорій|Олесь|Василь|Михайло|Юрій|Борис|Дмитро|Максим|Павло|"
    r"Степан|Петро|Олександр|Олена|Ольга|Наталя|Ліна|Ганна|Софія|Данило|Семен|Пантелеймон|Григір|Євген|"
    r"Володимир|Андрій|Анатолій|Віктор|Микола|Сергій|Федір|Яків|Ярослав|Роман|Кость|Архип|Гнат|Левко|"
    r"Сава|Валер['’ʼ]ян|Тодось|Улас|Олекса|Ірина|Зінаїда|Любов|Катря|Надія|Марія|Оксана)\s+"
    r"[А-ЯІЇЄҐ][а-яіїєґ'’ʼ-]+(?:-[А-ЯІЇЄҐ][а-яіїєґ'’ʼ-]+)*"  # Панас Мирний, Леся Українка, Марко Вовчок
    r"|З\s+(?:газети|газет|журналу|журналів|радіо|телепередачі|виступу|доповіді|листа|щоденника|народних\s+уст|уст\s+народу|нар\.\s*уст|фольклору|пісні|казки|літопису|Біблії|книги|твору|інтерв['’ʼ]ю|кінофільму).*"
    r"|Укр\.\s*(?:пісні|нар\.\s*(?:пісні|казки|думи|присл\.|приказки)|думи|казки|присл\.|приказки|балади|драми|байки|легенди).*"
    r"|Нар\.\s*(?:пісні|казки|думи|творчість|присл\.|приказки|лірика|гумор|сатира).*"
    r"|Українські\s+.*"
    r"|Народн[іа]\s+.*"
    r"|Минуле\s+укр\.\s+театру.*"
    r"|Історія\s+.*"
    r"|Слово\s+про\s+.*"
    r"|Літопис\s+.*"
    r"|Біблія.*"
    r"|Євангеліє.*"
    r"|Фольклор.*"
    r"|Прислів['’ʼ]я.*"
    r"|Загадки.*"
    r"|Колядки.*"
    r"|Пісні\s+.*"
    r"|Казки\s+.*"
    r"|Думи.*"
    r"|Байки.*"
    r"|Із\s+(?:газети|журналу|книги|літопису|пісні|казки|нар\.).*"
    r"|Антологія\s+.*"
    r"|Хрестоматія\s+.*"
    r"|Номис.*"
    r"|Франко.*"
    r"|Котляревський.*"
    r"|Шевченко.*"
    r"|Квітка-Основ['’ʼ]яненко.*"
    r"|Карпенко-Карий.*"
    r"|Коцюбинський.*"
    r"|Старицький.*"
    r"|Кропивницький.*"
    r"|Грінченко.*"
    r"|Куліш.*"
    r"|Сковорода.*"
    r"|Гребінка.*"
    r"|Гулак-Артемовський.*"
    r"|Руданський.*"
    r"|Тичина.*"
    r"|Рильський.*"
    r"|Сосюра.*"
    r"|Гончар.*"
    r"|Стельмах.*"
    r"|Довженко.*"
    r"|Яновський.*"
    r"|Головко.*"
    r"|Смолич.*"
    r"|Панч.*"
    r"|Вишня.*"
    r"|Козланюк.*"
    r"|Тютюнник.*"
    r"|Загребельний.*"
    r"|Бажан.*"
    r"|Малишко.*"
    r"|Первомайський.*"
    r"|Збанацький.*"
    r"|Дмитерко.*"
    r"|Собко.*"
    r"|Козаченко.*"
    r"|Шиян.*"
    r"|Рудь.*"
    r"|Кучер.*"
    r"|Минко.*"
    r"|Цюпа.*"
    r"|Мушкетик.*"
    r"|Земляк.*"
    r"|Іваничук.*"
    r"|Дрозд.*"
    r"|Шевчук.*"
    r"|Костенко.*"
    r"|Симоненко.*"
    r"|Вінграновський.*"
    r"|Драч.*"
    r"|Павличко.*"
    r"|Олійник.*"
    r"|Стус.*"
    r"|Кобилянська.*"
    r"|Стефаник.*"
    r"|Мартович.*"
    r"|Черемшина.*"
    r"|Хоткевич.*"
    r"|Винниченко.*"
    r"|Підмогильний.*"
    r"|Хвильовий.*"
    r"|Куліш.*"
    r"|Антоненко-Давидович.*"
    r"|Багряний.*"
    r"|Самчук.*"
    r"|Осьмачка.*"
    r"|Барка.*"
    r"|Маланюк.*"
    r"|Олесь.*"
    r"|Вороний.*"
    r"|Тесленко.*"
    r"|Васильченко.*"
    r"|Копиленко.*"
    r"|Корнійчук.*"
    r"|Ле.*"
    r"|Скляренко.*"
    r"|Тулуб.*"
    r"|Вільде.*"
    r"|Ільченко.*"
    r"|Логвиненко.*"
    r"|Гордієнко.*"
    r"|Чабанівський.*"
    r"|Журахович.*"
    r"|Большак.*"
    r"|Гуцало.*"
    r"|Щербак.*"
    r"|Яворівський.*"
    r"|Федорів.*"
    r"|Владко.*"
    r"|Трублаїні.*"
    r"|Донченко.*"
    r"|Іваненко.*"
    r"|Забіла.*"
    r"|Воронько.*"
    r"|Сенченко.*"
    r"|Шовкопляс.*"
    r"|Рябокляч.*"
    r"|Бойченко.*"
    r"|Бедзик.*"
    r"|Хижняк.*"
    r"|Міщенко.*"
    r"|Качура.*"
    r"|Досвітній.*"
    r"|Епік.*"
    r"|Ірчан.*"
    r"|Кириленко.*"
    r"|Микитенко.*"
    r"|Кочерга.*"
    r"|Мамонтов.*"
    r"|Кротевич.*"
    r"|Бурлака.*"
    r"|Чорнобривець.*"
    r"|Автомонов.*"
    r"|Баш.*"
    r"|Близнець.*"
    r"|Гжицький.*"
    r"|Гримайло.*"
    r"|Дашкієв.*"
    r"|Десняк.*"
    r"|Зарудний.*"
    r"|Земляк.*"
    r"|Ільницький.*"
    r"|Канівець.*"
    r"|Кібець.*"
    r"|Коломієць.*"
    r"|Кондратенко.*"
    r"|Крижанівський.*"
    r"|Лебідь.*"
    r"|Лісовий.*"
    r"|Лозовий.*"
    r"|Масенко.*"
    r"|Мельник.*"
    r"|Мордовець.*"
    r"|Муратов.*"
    r"|Нагнибіда.*"
    r"|Нехода.*"
    r"|Носенко.*"
    r"|Опанасенко.*"
    r"|Палажченко.*"
    r"|Пільгук.*"
    r"|Підсуха.*"
    r"|Познанська.*"
    r"|Полторацький.*"
    r"|Речмедін.*"
    r"|Романівська.*"
    r"|Руденко.*"
    r"|Свідзінський.*"
    r"|Сиротюк.*"
    r"|Смілянський.*"
    r"|Соколов.*"
    r"|Стаднюк.*"
    r"|Степанюк.*"
    r"|Стороженко.*"
    r"|Ткач.*"
    r"|Томчаній.*"
    r"|Упеник.*"
    r"|Усенко.*"
    r"|Фомін.*"
    r"|Хорунжий.*"
    r"|Чендей.*"
    r"|Чорний.*"
    r"|Шаповал.*"
    r"|Шеремет.*"
    r"|Шпорта.*"
    r"|Юхвід.*"
    r"|Ярош.*"
    r")[.,\s\d-]*$"
)

# Number of a sense: at the start or after the end of a sentence or example («…; 2. Дуже», «2.перед ким»).
_SENSE_NUM_RE = re.compile(r"(?:^|(?<=[.!?…;)»”])|(?<=[.!?…;)»”]\s))(\d+)\.(?:\s+|(?=[А-Яа-яІЇЄҐіїєґ]))")
_OPENS_SENTENCE = "—–-«\"„“["
# A form of the idiom that stands as a sentence of its own before its example: «над голова́ми. Цілий день…».
_SUB_VARIANT_RE = re.compile(r"(\[?[а-яіїєґ][^!?…]{2,95}?[.!?…])\s*(?=[А-ЯІЇЄҐ—–\[«„“\"-]|$)")
# Traces of an example inside a meaning: quotation marks, a cut «..», speech after a dash, a speaker, an author.
_EXAMPLE_TRACE_RE = re.compile(
    r"[“”„]|\.\.(?!\.?$)|[.!?…]\s?[—–]|^[—–]|\[[^\]]*:\]|\([А-ЯІЇЄҐ][^()]*\)|[а-яіїєґ\u0301][.!?…][А-ЯІЇЄҐ]"
)
# How the dictionaries word a meaning, and what stands only in quotations. Checked on every example of 2003.
_MEANING_WORDING_RE = re.compile(
    r"(?!(?:Мати|Свати|Відбиватися руками|[А-Яа-яіїєґ]+нти)\b)[А-ЯІЇЄҐ][а-яіїєґ'’\u0301]+(?:ти|тися)\b|Уживається\b|(?:Хтось|Такий|Той)\b"
    r"|(?:Який|Яка|Яке|Які)\b|(?:Дуже|Зовсім|Повністю|Швидко)\b|[^.]*-небудь\b"
)
_NARRATION_RE = re.compile(r"[!?…\[“«—]|\s[А-ЯІЇЄҐ]|\b(?:я|ми|мені|він|вона|вони|б|би|бо|хочеться)\b")


@dataclass(frozen=True)
class ParsedExample:
    text: str
    author: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"text": self.text, "author": self.author}


@dataclass(frozen=True)
class ParsedSense:
    number: int | None
    grammar_note: str
    sense: str
    examples: list[ParsedExample] = field(default_factory=list)
    sub_variants: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "grammar_note": self.grammar_note,
            "sense": self.sense,
            "examples": [ex.to_dict() for ex in self.examples],
            "sub_variants": list(self.sub_variants),
        }


@dataclass(frozen=True)
class ParsedIdiomArticle:
    headword_formula: str
    grammar_note: str
    homonym_number: int | None
    senses: list[ParsedSense]
    clean_text: str
    source_id: str
    source_citation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "headword_formula": self.headword_formula,
            "grammar_note": self.grammar_note,
            "homonym_number": self.homonym_number,
            "senses": [s.to_dict() for s in self.senses],
            "clean_text": self.clean_text,
            "source_id": self.source_id,
            "source_citation": self.source_citation,
        }


def validate_no_forbidden_sources(source_id: str, text: str = "") -> None:
    """Fail closed if a forbidden source (old Atlas, СУМ-11, Russian) is passed."""
    if source_id not in ALLOWED_SOURCE_IDS:
        raise ValueError(f"forbidden or unregistered idiom source_id: {source_id!r}")
    if text and FORBIDDEN_SOURCE_PATTERNS.search(text):
        raise ValueError(f"forbidden source marker detected in text for {source_id!r}")


def _normalize_whitespace_and_stress(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = _MULTI_ACUTE_RE.sub(ACUTE, text)
    text = text.replace("\xa0", " ")
    return _MULTI_SPACE_RE.sub(" ", text).strip()


def clean_frazeolohichnyi_headwords(raw_word: str) -> list[str]:
    """Strip Lingvo XML/brace control markup from ``frazeolohichnyi.word``."""
    stripped = _XML_TAG_RE.sub("\x01", raw_word)
    stripped = re.sub(r"[{}≤≥]", " ", stripped)
    out: list[str] = []
    for piece in stripped.split("\x01"):
        cleaned = _normalize_whitespace_and_stress(piece).strip()
        if cleaned and cleaned not in out:
            out.append(cleaned)
    return out


def clean_frazeolohichnyi_definition(raw_definition: str) -> list[str]:
    """Clean one ``frazeolohichnyi.definition`` row into 1+ clean article strings.

    Removes every Lingvo DSL control mark:
    - ``[']X[/']`` and ``{[']}X{[/']}`` -> ``X`` + U+0301 (exact source stress)
    - ``≤`` / ``≥`` -> ``[`` / ``]`` (original 2003 print brackets)
    - ``{{...}}`` embedded homonym-article separators -> splits into separate articles
    - Any stray XML tag or unmatched brace is removed cleanly.
    """
    text = html.unescape(raw_definition)
    # Split merged homonym entries on {{...}} BEFORE stripping stress, because the {{...}}
    # block itself contains a duplicate index headword for the second homonym article.
    parts = _SUB_ARTICLE_SEP_RE.split(text)
    cleaned_articles: list[str] = []
    for part in parts:
        part = _STRESS_DSL_RE.sub(lambda m: m.group(1) + ACUTE, part)
        part = part.replace("≤", "[").replace("≥", "]")
        part = _XML_TAG_RE.sub(" ", part)
        part = part.replace("{", "").replace("}", "")
        # Misprints of the store: a Hebrew point for a full stop, a full stop inside the idiom «як (мов…). Мама́й пройшо́в».
        part = _normalize_whitespace_and_stress(part.replace("\u05b4", "."))
        part = re.sub(r"^([а-яіїєґ]+ \([^()]*\))\.(?= [А-ЯІЇЄҐ])", r"\1", part)
        # Three times the separator itself is missing: «…(О. Гончар). 2 о́ко за о́ко; зуб за зуб. Уживається…».
        cleaned_articles += [article for article in re.split(r"(?<=\)\.) (?=2 [а-яіїєґ])", part) if article]
    return cleaned_articles


def clean_ulif_pcl_html(raw_html: str) -> str:
    """Clean ULIF's ``div.p_cl`` HTML into plain text with source stress intact.

    Preserves combining acute marks (collapsing ULIF's doubled ``\\u0301\\u0301``
    artifact to a single U+0301), normalizes ``&nbsp;`` and inline spacing, and
    strips all HTML tags without shortening or inventing any text.
    """
    text = re.sub(r"<br\s*/?>", " ", raw_html, flags=re.IGNORECASE)
    text = re.sub(r"</p>\s*<p[^>]*>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = _normalize_whitespace_and_stress(text)
    # Fix ULIF HTML spacing artifacts around punctuation like " ." or " ," or "Г . Хоткевич"
    text = re.sub(r"\s+([,;:!?])", r"\1", text)
    text = re.sub(r"([(\[«])\s+", r"\1", text)
    text = re.sub(r"\s+([)\]»])", r"\1", text)
    # Normalize "1. " glued directly after a period: ").2." -> "). 2."
    text = re.sub(r"([.!?)\]])(\d+\.\s+)", r"\1 \2", text)
    return text.strip()


def _is_non_terminal_period(text: str, dot_pos: int, next_non_space: str) -> bool:
    """Return True if the period at *dot_pos* ends an abbreviation, not a sentence."""
    before = text[:dot_pos].rstrip()
    if not before:
        return True
    # Check ellipsis ".." or "..."
    if before.endswith("."):
        return True
    # Single-letter initial like "М." or "І."
    if re.search(r"(?:^|[\s(—–-])([А-ЯІЇЄҐ])$", before):
        return True
    word_m = re.search(r"([а-яіїєґА-ЯІЇЄҐ'-]+)$", before.replace(ACUTE, ""))
    if word_m:
        token = word_m.group(1).lower().strip("-")
        if token in _STRICT_NON_TERMINAL_ABBREVS:
            return True
        if token in _REGISTER_OR_ENDING_ABBREVS:
            # Register/collocation abbreviations end the clause when followed by a numbered sense
            # ("1.") or an uppercase definition sentence ("Ні за яких..."), NOT before lowercase notes.
            return not (
                next_non_space
                and (next_non_space[0].isupper() or next_non_space[0].isdigit() or next_non_space[0] in _OPENS_SENTENCE)
            )
    return False


def _sub_variant_at(text: str) -> str | None:
    """Return the variant sentence at the start of *text*: short, in small letters and with stress marks."""
    m = _SUB_VARIANT_RE.match(text)
    if m is None or ACUTE not in m.group(1) or len(m.group(1).split()) > 12:
        return None
    inner = (dot.start() for dot in re.finditer(r"\.(?=\s)", m.group(1)))
    return m.group(1) if all(_is_non_terminal_period(text, dot, "а") for dot in inner) else None


def _unmatched_openers(text: str) -> frozenset[int]:
    stacks: dict[str, list[int]] = {")": [], "]": []}
    for i, ch in enumerate(text):
        if ch in "([":
            stacks[")" if ch == "(" else "]"].append(i)
        elif ch in ")]" and stacks[ch]:
            stacks[ch].pop()
    return frozenset(stacks[")"] + stacks["]"])


def _find_sentence_end(
    text: str, start: int = 0, *, variants: bool = False, unmatched: frozenset[int] = frozenset()
) -> int | None:
    """Find the index of the first real sentence-ending punctuation from *start*.

    With *variants* a variant of the idiom in small letters also begins a new sentence. The print sometimes
    forgets a closing bracket; such an opening one (*unmatched*) does not hide the rest of the article.
    """
    depth = {")": 0, "]": 0}
    i = start
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in "([" and i not in unmatched:
            depth[")" if ch == "(" else "]"] += 1
        elif ch in ")]" and depth[ch] > 0:
            depth[ch] -= 1
            # «(… і т.ін.) Холодним потом…»: the only full stop stands inside the brackets.
            if variants and not any(depth.values()) and re.match(r"\.\)\s+[А-ЯІЇЄҐ]", text[i - 1 :]):
                return i
        elif not any(depth.values()) and ch in ".!?…":
            end = i
            while end + 1 < n and text[end + 1] in ".…":
                end += 1
            rest = text[end + 1 :].lstrip()
            opens = not rest or rest[0].isupper() or rest[0].isdigit() or rest[0] in _OPENS_SENTENCE or rest[:2] == ".."
            variant = variants and _sub_variant_at(rest) is not None
            # The print also forgets the space: «без додатка.Згадуючи», «такий же.— Не минеш».
            glued = i > 0 and (text[i - 1].islower() or text[i - 1] in ACUTE + ")") and rest[:1] != "-"
            if end + 1 < n and not text[end + 1].isspace() and not glued:
                opens = False
            if end > i or ch == "…":
                cut_quote = text[i : end + 1] == ".."  # «…співців і т. ін.).. У народі»: the quotation begins with a cut
                if opens and end + 1 < n and (glued or not cut_quote):
                    return i if cut_quote else end
            elif ch == "." and _is_non_terminal_period(text, i, rest) and not (
                variant and re.search(r"(?:ін|под|тощо)$", text[:i])
            ):
                pass
            elif opens or variant:
                return i
            i = end
        i += 1
    if any(depth.values()) and not unmatched:
        return _find_sentence_end(text, start, variants=variants, unmatched=_unmatched_openers(text))
    return None


def _min_headword_cover_pos(head_block: str, known_headwords: tuple[str, ...]) -> int:
    """Return the minimum split offset in *head_block* so no known headword is truncated."""
    if not known_headwords:
        return 0
    block_plain = unicodedata.normalize("NFC", head_block).replace(ACUTE, "").replace("’", "'").replace("ʼ", "'").lower()
    # Map each index in block_plain back to its character offset in head_block
    plain_to_raw: list[int] = []
    for idx, ch in enumerate(unicodedata.normalize("NFC", head_block)):
        if ch != ACUTE:
            plain_to_raw.append(idx)
    plain_to_raw.append(len(unicodedata.normalize("NFC", head_block)))

    min_pos = 0
    for kw in known_headwords:
        kw_plain = unicodedata.normalize("NFC", kw).replace(ACUTE, "").replace("’", "'").replace("ʼ", "'").strip(" .,").lower()
        if not kw_plain:
            continue
        if block_plain.startswith(kw_plain) and (
            len(block_plain) == len(kw_plain) or not block_plain[len(kw_plain)].isalnum()
        ):
            min_pos = max(min_pos, plain_to_raw[len(kw_plain)])
    return min_pos


def _split_headword_and_grammar(
    head_block: str,
    *,
    known_headwords: tuple[str, ...] = (),
) -> tuple[str, str]:
    """Separate the idiom headword formula from trailing valency/register notes.

    Never splits inside parentheses/brackets, never splits before covering any
    *known_headwords* prefix (e.g. ``ні з чим``), and only treats pronouns
    (``кого/чого/чим/який``) as valency when they form a trailing tail with no
    following idiom words (preventing splits like ``ні | з чим не розминеться``).
    """
    min_pos = _min_headword_cover_pos(head_block, known_headwords)

    def _balanced(prefix: str) -> bool:
        return prefix.count("(") == prefix.count(")") and prefix.count("[") == prefix.count("]")

    split_pos: int | None = None
    # 1. Explicit register/collocation/valency-phrase marker (e.g. ", розм.", "зі сл.", "і без додатка")
    for m in _REGISTER_NOTE_START_RE.finditer(head_block):
        if m.start() >= min_pos and _balanced(head_block[: m.start()]):
            split_pos = m.start()
            break

    # 2. Trailing valency pronoun tail within the candidate headword portion
    head_candidate = head_block[:split_pos] if split_pos is not None else head_block
    vm = _TRAILING_VALENCY_START_RE.search(head_candidate)
    if vm is not None and vm.start() >= min_pos and _balanced(head_candidate[: vm.start()]):
        # Guard against splitting an entire short idiom down to a single particle/preposition
        before_valency = head_candidate[: vm.start()].strip(" ,;")
        if len(before_valency.replace(ACUTE, "")) > 3 or " " in before_valency:
            split_pos = vm.start()

    if split_pos is None:
        return head_block.strip(" ,;"), ""
    return head_block[:split_pos].strip(" ,;"), head_block[split_pos:].lstrip(" ,;").strip()


def _split_examples_block(examples_text: str) -> tuple[list[ParsedExample], list[dict[str, Any]]]:
    """Split a block of literary citations into ``(examples, sub_variants)``.

    Examples in the 2003/ULIF dictionary are separated by ``;`` or ``.`` after
    ``(<Author>)``. A sub-variant headword (stressed lowercase phrase followed by
    ``.`` before its own example, e.g. ``ада́мові слі́зки. А я совітував... (Т. Шевченко).``)
    is preserved either as a ``sub_variants`` item or kept intact without dropping text.
    """
    text = examples_text.strip()
    if not text:
        return [], []

    examples: list[ParsedExample] = []
    sub_variants: list[dict[str, Any]] = []
    cursor = 0
    current_sub_head: str | None = None

    for m in _EXAMPLE_END_RE.finditer(text):
        author_cand = m.group(1).strip()
        if not _AUTHOR_CITE_RE.match(author_cand):
            continue
        seg = text[cursor : m.start()].strip()
        cursor = m.end()
        # Strip leading ";" or "." separator left over from previous example
        seg = seg.lstrip("; ").strip()
        if not seg:
            continue

        variant = _sub_variant_at(seg)
        if variant is not None:
            current_sub_head = variant.rstrip(".")
            seg = seg[len(variant) :].strip()

        ex = ParsedExample(text=seg, author=author_cand)
        if current_sub_head is not None:
            sub_variants.append({"variant_headword": current_sub_head, "example": ex.to_dict()})
        else:
            examples.append(ex)

    # Never drop trailing text if an example had no parenthetical author!
    remainder = text[cursor:].lstrip("; ").strip()
    variant = _sub_variant_at(remainder)
    if variant is not None:
        current_sub_head = variant.rstrip(".")
        remainder = remainder[len(variant) :].strip()
    if remainder or variant:
        if current_sub_head is not None:
            sub_variants.append(
                {"variant_headword": current_sub_head, "example": ParsedExample(text=remainder, author=None).to_dict()}
            )
        else:
            examples.append(ParsedExample(text=remainder, author=None))

    return examples, sub_variants


def _extract_sense_grammar_prefix(text: str) -> tuple[str, str]:
    """Extract a leading sense-level grammar/register note (including ``... і т.ін.``).

    Uses ``_find_sentence_end`` so dotted abbreviations like ``зі сл. лаяти і т.ін.``
    terminate cleanly right before the uppercase sense definition.
    """
    if not _SENSE_GRAMMAR_STARTER_RE.match(text.replace(ACUTE, "")):
        return "", text
    end_idx = _find_sentence_end(text, 0)
    if end_idx is None or end_idx > 180:
        return "", text
    rest = text[end_idx + 1 :].strip()
    if not rest or not rest[0].isupper():
        return "", text
    note = text[:end_idx].strip(" ,")
    return note, rest


def _shade_end(text: str) -> int | None:
    """Return the end of the shade of meaning, with its grammar note, at the start of *text*."""
    _note, shade = _extract_sense_grammar_prefix(text)
    end = _find_sentence_end(shade, variants=True)
    cut = len(shade) if end is None else end + 1
    if not shade[:1].isupper() or _EXAMPLE_TRACE_RE.search(shade[:cut]):
        return None  # only a label («// безос.»), or a quotation follows at once
    return len(text) - len(shade) + cut


def _mark_shades(examples_text: str) -> str:
    """Put back the sign «//» that our copy of the 2003 dictionary lost: «…(О. Довженко); Який відрізняється…»."""

    def mark(m: re.Match[str]) -> str:
        tail = examples_text[m.end() :].strip()
        end = _shade_end(tail)
        if end is None or end == len(tail):
            return m.group()
        note, shade = _extract_sense_grammar_prefix(tail)
        quoted = _NARRATION_RE.search(tail[len(tail) - len(shade) + 1 : end])
        return f"{m.group()}// " if not quoted and (note or _MEANING_WORDING_RE.match(shade)) else m.group()

    return re.sub(r"\([^()]{2,90}\);\s*", mark, examples_text)


def _parse_single_sense_body(number: int | None, body: str, *, lost_shade_signs: bool = False) -> ParsedSense:
    """Parse one sense body into ``(grammar_note, sense_definition, examples, sub_variants)``."""
    text = body.strip()
    grammar_note, text = _extract_sense_grammar_prefix(text)

    # Find where the sense definition ends and examples begin.
    # In the 2003/ULIF dictionary, the definition is 1+ sentences before the first
    # example sentence (which ends in an author citation "(Author)").
    # Strategy: locate the sentence boundary right after the definition sentence(s).
    # Usually the definition is the FIRST sentence; if no author citation exists in the
    # remainder, check whether there is a second sentence that's an unattributed example.
    end_idx = _find_sentence_end(text, variants=True)
    if end_idx is None:
        return ParsedSense(number=number, grammar_note=grammar_note, sense=text, examples=[], sub_variants=[])

    sense_def = text[: end_idx + 1].strip()
    rest = re.sub(r"^\.\s+", "", text[end_idx + 1 :].strip())
    if not rest:
        return ParsedSense(number=number, grammar_note=grammar_note, sense=sense_def, examples=[], sub_variants=[])

    # «// Забутися. Все, що снилось…»: a shade of the meaning, printed after the examples, stays with the meaning.
    examples: list[ParsedExample] = []
    sub_variants: list[dict[str, Any]] = []
    if lost_shade_signs:
        rest = _mark_shades(rest)
    for part in re.split(r"(?<=[.!?…;)])\s*(?=//)", rest):
        shade = part.removeprefix("//").strip()
        if part.startswith("//") and (shade_end := _shade_end(shade)) is not None:
            sense_def = f"{sense_def} // {shade[:shade_end]}"
            part = shade[shade_end:]
        part_examples, part_variants = _split_examples_block(part)
        examples += part_examples
        sub_variants += part_variants
    return ParsedSense(
        number=number,
        grammar_note=grammar_note,
        sense=sense_def,
        examples=examples,
        sub_variants=sub_variants,
    )


def parse_idiom_article(
    clean_text: str,
    *,
    source_id: str,
    source_citation: str | None = None,
    known_headwords: tuple[str, ...] = (),
) -> ParsedIdiomArticle:
    """Structure a cleaned ULIF or 2003 idiom article into headword, grammar, senses, and examples.

    Guarantees:
    - No forbidden source (enforces ``validate_no_forbidden_sources``).
    - No residual Lingvo DSL / HTML control marks.
    - Nothing invented, nothing shortened: full ``clean_text`` is preserved verbatim.
    """
    validate_no_forbidden_sources(source_id, clean_text)
    if RESIDUAL_CONTROL_RE.search(clean_text):
        raise ValueError(f"uncleaned control marks remain in article text: {clean_text[:120]!r}")

    citation = source_citation or (ULIF_CITATION if source_id == ULIF_SOURCE_ID else FRAZ_2003_CITATION)
    working = _normalize_whitespace_and_stress(clean_text)

    # Optional leading homonym article number ("1 б'ю...", "2 влучати...")
    homonym_number: int | None = None
    hm = re.match(r"^(\d+)\s+(?!\.)", working)
    if hm:
        homonym_number = int(hm.group(1))
        working = working[hm.end() :].strip()

    # Split headword+grammar block from senses/body at the first terminal period/exclamation/question,
    # OR before a numbered sense " 1. " when the 2003 source omitted the period after the headword.
    head_end = _find_sentence_end(working, 0)
    sense1_m = re.search(r"(?<!\d)\s+(?=1\.(?:\s|[А-ЯІЇЄҐ]))", working)
    if sense1_m is not None and (head_end is None or sense1_m.start() < head_end):
        head_block = working[: sense1_m.start()].strip().removesuffix(".")
        body = working[sense1_m.end() :].strip()
    elif head_end is None:
        headword_formula, grammar_note = _split_headword_and_grammar(working, known_headwords=known_headwords)
        return ParsedIdiomArticle(
            headword_formula=headword_formula,
            grammar_note=grammar_note,
            homonym_number=homonym_number,
            senses=[],
            clean_text=clean_text,
            source_id=source_id,
            source_citation=citation,
        )
    else:
        head_block = working[:head_end].strip()
        # Keep terminal ! or ? as part of the headword formula (e.g. "а там хоч і не розвидняйсь!")
        if working[head_end] in "!?…" or working[: head_end + 1].endswith("..."):
            head_block = working[: head_end + 1].strip()
        body = working[head_end + 1 :].lstrip(" .")

    headword_formula, grammar_note = _split_headword_and_grammar(head_block, known_headwords=known_headwords)

    # Check for numbered senses: "1. ... 2. ... 3. ..."
    senses: list[ParsedSense] = []
    lost_signs = source_id == FRAZ_2003_SOURCE_ID
    if body and not re.match(r"1\.(?:\s|[А-ЯІЇЄҐ])", body) and re.search(r"\)[.;]\s*2\.\s*[А-Яа-яІЇЄҐіїєґ]", body):
        body = f"1. {body}"  # the print forgot the first number
    if re.match(r"1\.(?:\s|[А-ЯІЇЄҐ])", body):
        # Ascending sense numbers 1., 2., 3., ... outside parentheses
        markers: list[tuple[int, int, int]] = []
        for m in _SENSE_NUM_RE.finditer(body):
            num = int(m.group(1))
            expected = len(markers) + 1  # the print also repeats a number: «1. … 2. … 2. …»
            in_order = num == expected or num == len(markers) > 1
            if in_order and body.rfind("(", 0, m.start()) <= body.rfind(")", 0, m.start()):
                markers.append((m.start(), m.end(), expected))
        for idx, (_s, content_start, num) in enumerate(markers):
            content_end = markers[idx + 1][0] if idx + 1 < len(markers) else len(body)
            senses.append(_parse_single_sense_body(num, body[content_start:content_end], lost_shade_signs=lost_signs))
    elif body:
        senses.append(_parse_single_sense_body(None, body, lost_shade_signs=lost_signs))

    return ParsedIdiomArticle(
        headword_formula=headword_formula,
        grammar_note=grammar_note,
        homonym_number=homonym_number,
        senses=senses,
        clean_text=clean_text,
        source_id=source_id,
        source_citation=citation,
    )


def meaning_is_damaged(article: ParsedIdiomArticle) -> bool:
    """Say whether the parser failed to take whole meanings out of the article, so that no card may show them."""
    if not article.senses:
        return True
    for sense in article.senses:
        # Small letters begin a grammar note that the parser did not know, or a meaning that the print itself begins so.
        plain_words = len(sense.sense.split()) >= 5 and not re.search(rf"{ACUTE}|\.\s", sense.sense)
        if not (sense.sense.lstrip("[")[:1].isupper() or plain_words) or _EXAMPLE_TRACE_RE.search(sense.sense):
            return True
        if re.search(rf"(?<!протил)(?<!\sт)\.\s[а-яіїєґ][^.]*{ACUTE}", sense.sense.split(" // ")[0]):
            return True  # a variant of the idiom hangs behind the meaning
        texts = [e.text for e in sense.examples] + [v["example"]["text"] for v in sense.sub_variants]
        lost = rf"(?:^|[.;)]\s?){(sense.number or 1) + 1}\.\s?[А-Яа-яІЇЄҐіїєґ]"
        if any(re.search(lost, text) for text in texts):
            return True
    return False


def article_to_dict(article: ParsedIdiomArticle) -> dict[str, Any]:
    """Serialize a ``ParsedIdiomArticle`` to a JSON-compatible dictionary."""
    return asdict(article)
