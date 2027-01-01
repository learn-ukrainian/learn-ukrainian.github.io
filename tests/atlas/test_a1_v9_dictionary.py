"""Defect-class tests for A1 v9 dictionary header parsing and stress fallback (no live stores)."""

from __future__ import annotations

from typing import Any

from scripts.atlas.a1_v9 import compiler, paradigm
from scripts.atlas.a1_v9 import dictionary as dic
from scripts.atlas.word_card_meanings import mirror_partitions, vts_partitions


def _mirror(aid: int, headword: str, text: str) -> dict[str, Any]:
    return {
        "table": "sum20_mirror_articles",
        "id": aid,
        "headword": headword,
        "article_text": text,
        "sha256": "0" * 64,
    }


def _vts(aid: int, text: str) -> dict[str, Any]:
    return {
        "table": "slovnyk_me_entries",
        "id": aid,
        "headword": text.split()[0],
        "article_text": text,
        "sha256": "0" * 64,
    }


def _sum20(aid: int, headword: str, text: str) -> dict[str, Any]:
    return {
        "table": "sum20_articles",
        "id": aid,
        "headword": headword,
        "article_text": text,
        "sha256": "0" * 64,
    }


def _fit(source: dict[str, Any], spelling: str, pos: str) -> list[dict[str, Any]]:
    return [p for p in dic.partitions(source, spelling) if dic._pos_fits(pos, dic.partition_pos(source, p))]


def test_mirror_period_head_and_roman_pos_sections_bind_only_matching_pos():
    """Defect class: period-terminated СУМ-20 mirror headers and multi-POS articles unresolved or binding wrong POS."""
    poky = _mirror(
        90708,
        "поки",
        "поки ПО́КИ. 1. присл. У даний момент, зараз. 2. спол. До того часу, як щось відбудеться. Джерело: СУМ-20",
    )
    adv_parts = _fit(poky, "поки", "adv")
    conj_parts = _fit(poky, "поки", "conj")
    assert len(adv_parts) == 1 and len(conj_parts) == 1
    assert adv_parts[0]["span"] != conj_parts[0]["span"]
    assert adv_parts[0]["head"] == "по́ки" and conj_parts[0]["head"] == "по́ки"
    conj_senses = dic.senses(poky, conj_parts[0])
    assert [s["number"] for s in conj_senses["senses"]] == [2]
    assert conj_senses["senses"][0]["definition"] == "До того часу, як щось відбудеться."

    chomu = _mirror(
        157376,
        "чому",
        "чому ЧОМУ́. 1. займ., дав. відм. від що 1. 2. у знач. присл. Уживається на початку речення. Джерело: СУМ-20",
    )
    assert len(_fit(chomu, "чому", "pron")) == 1
    chomu_adv = _fit(chomu, "чому", "adv")
    assert len(chomu_adv) == 1
    assert dic.senses(chomu, chomu_adv[0])["senses"][0]["definition"] == "Уживається на початку речення."

    tak = _mirror(
        137235,
        "так",
        "так ТАК. I. присл. 1. Означає спосіб дії. II. част. 1. Виражає ствердження. Джерело: СУМ-20",
    )
    tak_adv = _fit(tak, "так", "adv")
    tak_part = _fit(tak, "так", "part")
    assert len(tak_adv) == 1 and tak_adv[0]["partition"] == "I"
    assert len(tak_part) == 1 and tak_part[0]["partition"] == "II"
    assert dic.senses(tak, tak_part[0])["senses"][0]["definition"] == "Виражає ствердження."

    # Non-contiguous sections of the same class must both remain so the compiler holds them as unbound homonyms.
    dup = _mirror(
        1,
        "поки",
        "поки ПО́КИ. 1. присл. Перше значення. 2. спол. Друге значення. 3. присл. Третє значення. Джерело: СУМ-20",
    )
    assert len(_fit(dup, "поки", "adv")) == 2

    # Parenthetical variant before period («УЖЕ́ (ВЖЕ).») and unnumbered «Присл. до ...» («ПРИЄ́МНО.»).
    uzhe = _mirror(144539, "уже", "уже УЖЕ́ (ВЖЕ). 1. присл. Указує на остаточне здійснення дії. Джерело: СУМ-20")
    assert len(_fit(uzhe, "уже", "adv")) == 1 and _fit(uzhe, "уже", "adv")[0]["head"] == "уже́"
    pryiemno = _mirror(103550, "приємно", "приємно ПРИЄ́МНО. Присл. до приє́мний. Джерело: СУМ-20")
    p_adv = _fit(pryiemno, "приємно", "adv")
    assert len(p_adv) == 1
    assert dic.senses(pryiemno, p_adv[0])["senses"][0]["definition"] == "Присл. до приє́мний."


def test_mirror_parenthetical_i_variants_space_headers_and_missed_period_homonym():
    """Defect class: variant/space СУМ-20 mirror headers unresolved or verb «; мн.» misclassified as noun."""
    vulytsia = _mirror(
        22322,
        "вулиця",
        "вулиця ВУ́ЛИЦЯ (заст. У́ЛИЦЯ), і, ж. 1. Обмежений двома рядами будинків простір. Джерело: СУМ-20",
    )
    v_parts = _fit(vulytsia, "вулиця", "noun")
    assert len(v_parts) == 1 and v_parts[0]["head"] == "ву́лиця"
    assert vulytsia["article_text"][v_parts[0]["span"][0] :].startswith("ВУ́ЛИЦЯ (заст. У́ЛИЦЯ)")

    pozn = _mirror(
        90427,
        "познайомитися",
        "познайомитися ПОЗНАЙО́МИТИСЯ і розм., рідко ПОЗНАКО́МИТИСЯ, млюся, мишся; мн. познайо́мляться. "
        "Док. до знайо́митися. Джерело: СУМ-20",
    )
    pozn_parts = dic.partitions(pozn, "познайомитися")
    assert len(pozn_parts) == 1
    assert dic.partition_pos(pozn, pozn_parts[0]) == {"verb"}
    assert len(_fit(pozn, "познайомитися", "verb")) == 1
    assert len(_fit(pozn, "познайомитися", "noun")) == 0

    hobi = _mirror(152813, "хобі", "хобі ХО́БІ невідм., с. Яке-небудь захоплення. Джерело: СУМ-20")
    assert len(_fit(hobi, "хобі", "noun")) == 1 and _fit(hobi, "хобі", "noun")[0]["head"] == "хо́бі"

    neistota = _mirror(68498, "неістота", "неістота НЕІСТО́ТА лінгв. Граматична категорія. Джерело: СУМ-20")
    assert len(_fit(neistota, "неістота", "noun")) == 1

    # «ТЕПЛО́, а́, с. … ТЕ́ПЛО. 1. Присл. …»: second period-terminated head must not be swallowed by the noun.
    teplo = _mirror(
        138705,
        "тепло",
        "тепло ТЕПЛО́, а́, с. 1. Те саме, що теплота́ 1. ТЕ́ПЛО. 1. Присл. до те́плий. Джерело: СУМ-20",
    )
    assert len(_fit(teplo, "тепло", "noun")) == 1 and _fit(teplo, "тепло", "noun")[0]["head"] == "тепло́"
    assert len(_fit(teplo, "тепло", "adv")) == 1 and _fit(teplo, "тепло", "adv")[0]["head"] == "те́пло"


def test_mirror_single_letter_and_mixed_redirect_homonyms_isolate_each_class():
    """Defect class: single-letter headers missed, quoted letters misparsed, or redirect homonyms colliding."""
    ya = _mirror(
        162470,
        "я",
        "я Я¹, невідм., с. Тридцять третя літера. – “Я, я”! Я², мене́, займ. особ. 1. Уживається мовцем. Джерело: СУМ-20",
    )
    parts = dic.partitions(ya, "я")
    assert [p["partition"] for p in parts] == ["Я¹", "Я²"]
    assert len(_fit(ya, "я", "pron")) == 1 and _fit(ya, "я", "pron")[0]["partition"] == "Я²"

    v = _mirror(
        10936,
        "в",
        "в В¹, невідм., с. Третя літера. В² (У), рідко УВ – із знах. в.; прийм. 1. Уживається на означення. Джерело: СУМ-20",
    )
    assert len(_fit(v, "в", "prep")) == 1 and _fit(v, "в", "prep")[0]["partition"] == "В²"

    u = _mirror(
        143528,
        "у",
        "у У¹, невідм., с. Двадцять четверта літера. У² (В), рідко УВ, УВІ́ див. в². У³, У-У, виг. 1. Виражає почуття. Джерело: СУМ-20",
    )
    u_parts = dic.partitions(u, "у")
    assert [(p["partition"], p["pos"], p.get("redirect_to")) for p in u_parts] == [
        ("У¹", "noun", None),
        ("У²", "redirect", "в"),
        ("У³", "intj", None),
    ]
    assert _fit(u, "у", "prep") == []  # Redirect homonym never binds as a blank definition.

    ta = _mirror(137023, "та", "та ТА¹ див. той. ТА², спол. 1. Поєднує однорідні члени. Джерело: СУМ-20")
    ta_conj = _fit(ta, "та", "conj")
    assert len(ta_conj) == 1 and ta_conj[0]["partition"] == "ТА²"

    pity = _mirror(
        112449,
        "піти",
        "піти ПІ́ТИ див. пі́яти. ПІТИ́, піду́, пі́деш; док. 1. Почати пересуватися. Джерело: СУМ-20",
    )
    pity_verb = _fit(pity, "піти", "verb")
    assert len(pity_verb) == 1 and pity_verb[0]["head"] == "піти́"


def test_mirror_distinct_stress_headers_with_acute_adj_and_preposition_notes():
    """Defect class: unnumbered distinct-stress pairs and «у сполуч. із займ.» misclassified or unresolved."""
    pered = _mirror(
        81714,
        "перед",
        "перед ПЕРЕ́Д, у, ч. Передня частина. ПЕ́РЕД, у сполуч. із займ. “я” в оруд. в. одн. пе́реді, прийм. "
        "1. Уживається при позначенні. Джерело: СУМ-20",
    )
    assert len(_fit(pered, "перед", "prep")) == 1 and _fit(pered, "перед", "prep")[0]["head"] == "пе́ред"
    assert len(_fit(pered, "перед", "pron")) == 0

    biuro = _mirror(
        10126,
        "бюро",
        "бюро БЮ́РО, невідм., с., зах. Письмовий стіл. БЮРО́, невідм., с. Керівний орган. Джерело: СУМ-20",
    )
    b_parts = _fit(biuro, "бюро", "noun")
    assert [p["head"] for p in b_parts] == ["бю́ро", "бюро́"]

    typovyi = _mirror(
        139553,
        "типовий",
        "типовий ТИПОВИ́Й, а́, е́. Який є зразком. ТИПО́ВИЙ, а, е. Який відзначається ознаками. Джерело: СУМ-20",
    )
    assert [p["head"] for p in _fit(typovyi, "типовий", "adj")] == ["типови́й", "типо́вий"]

    pravylnyi = _mirror(
        99294,
        "правильний",
        "правильний ПРАВИ́ЛЬНИЙ, а, е, спец. 1. Прикм. до прави́ло. ПРА́ВИЛЬНИЙ, а, е. 1. Який відповідає правилам. Джерело: СУМ-20",
    )
    assert [p["head"] for p in _fit(pravylnyi, "правильний", "adj")] == ["прави́льний", "пра́вильний"]


def test_vts_implicit_head_genitive_pos_and_roman_partitions_filter_cross_refs():
    """Defect class: ВТС implicit-head nouns/preps/numerals, glued heads, and inline cross-ref Romans unresolved."""
    dub = _vts(2619, "дуб -а, ч. 1》 Багаторічне листяне дерево. Джерело: ВТС")
    assert len(_fit(dub, "дуб", "noun")) == 1
    assert dic.senses(dub, _fit(dub, "дуб", "noun")[0])["senses"][0]["definition"] == "Багаторічне листяне дерево."

    zub = _vts(4655, "зуб -а, ч. 1》 мн. зуби, -ів. Кістковий утвір у роті людини. Джерело: ВТС")
    z_sense = dic.senses(zub, _fit(zub, "зуб", "noun")[0])["senses"][0]
    assert z_sense["qualifier"] == "мн. зуби, -ів."
    assert z_sense["definition"] == "Кістковий утвір у роті людини."

    ukr = _vts(11965, "українці -ів, мн. (одн. українець, -нця, ч.; українка, -и, ж.). Нація України. Джерело: ВТС")
    assert len(_fit(ukr, "українці", "noun")) == 1
    assert dic.senses(ukr, _fit(ukr, "українці", "noun")[0])["senses"][0]["definition"] == "Нація України."

    dlia = _vts(2193, "для прийм., з род. в. 1》 Указує на особу. Джерело: ВТС")
    assert len(_fit(dlia, "для", "prep")) == 1

    dva = _vts(1858, "два ч. і с., дві, ж., двох, числ. кільк. 1》 Назва числа 2. Джерело: ВТС")
    assert len(_fit(dva, "два", "numr")) == 1

    z = _vts(
        3237,
        "з I невідм., с. Десята літера. II із, зі, рідко зо, прийм., з род. в. 1》 Вказує на предмет. Джерело: ВТС",
    )
    assert len(_fit(z, "з", "prep")) == 1 and _fit(z, "з", "prep")[0]["partition"] == "II"

    zaraz = _vts(3754, "зараз I з`аразприсл. 1》 В той самий момент. II зар`азприсл. 1》 Другий. Джерело: ВТС")
    assert [p["head"] for p in _fit(zaraz, "зараз", "adv")] == ["за́раз", "зара́з"]

    zakhidnyi = _vts(
        3949,
        "західний I зах`ідний-а, -е. 1》 Стос. до заходу (див. захід III 3)). II з`ахідний-а, -е. Прикм. до захід I; прот. східний. Джерело: ВТС",
    )
    zakh_parts = _fit(zakhidnyi, "західний", "adj")
    assert [(p["partition"], p["head"]) for p in zakh_parts] == [("I", "захі́дний"), ("II", "за́хідний")]

    kava = _vts(4779, "кава ка́ва I -и, ж. 1》 Тропічне дерево. II -и, ж., діал. Галка. III -и, ж. Напій. Джерело: ВТС")
    assert len(_fit(kava, "кава", "noun")) == 3  # All three remain so compiler holds as dictionary_homonym_unbound.


def test_redirects_empty_stubs_and_lowercase_vts_senses():
    """Defect class: bare/homonym redirects missed, empty mirror stubs given fake senses, or `див.` pointers emitted as definitions."""
    for src, target in (
        (_mirror(143876, "уві", "уві УВІ́ див. в². Джерело: СУМ-20"), "в"),
        (_mirror(81735, "передати", "передати ПЕРЕДА́ТИ див. передава́ти¹. Джерело: СУМ-20"), "передавати"),
        (_vts(13016, "із див. з II. Джерело: ВТС"), "з"),
        (_vts(4700, "зі див. з. Джерело: ВТС"), "з"),
        (_vts(4766, "йти див. іти. Джерело: ВТС"), "іти"),
    ):
        assert dic.redirect_target(src) == target

    stub = _mirror(55072, "молодший", "молодший МОЛО́ДШИЙ. Джерело: СУМ-20")
    assert dic.is_empty_stub(stub)
    assert dic.partitions(stub, "молодший") == []

    syno = _mirror(126653, "синьо-жовтий", "синьо-жовтий СИ́НЬО-ЖО́ВТИЙ, а , е. Джерело: СУМ-20")
    assert dic.is_empty_stub(syno)
    syno_senses = dic.senses(syno, dic.partitions(syno, "синьо-жовтий")[0])
    assert syno_senses["senses"][0]["definition"] == ""

    vts_lower = _vts(
        2075,
        "дивитися диви́тися дивлюся, дивишся; мн. дивляться; недок. "
        "1》 Спрямовувати погляд. 2》 розм. те саме, що бачити. 3》 див. мати. Джерело: ВТС",
    )
    s = dic.senses(vts_lower, _fit(vts_lower, "дивитися", "verb")[0])
    assert s["senses"][1]["definition"] == "те саме, що бачити."
    assert s["senses"][2]["definition"] == ""

    vts_paren_ref = _vts(2199, "до прийм., з род. в. 1》 у сполуч. з прийм. від (див. від 13)). Джерело: ВТС")
    assert dic.senses(vts_paren_ref, _fit(vts_paren_ref, "до", "prep")[0])["senses"][0]["definition"] == ""


class _MockReaders:
    def __init__(
        self,
        *,
        stress_result: dict[str, Any] | None = None,
        ulif_rows: dict[int, list[dict[str, Any]]] | None = None,
        sum20: list[dict[str, Any]] | None = None,
        mirror: list[dict[str, Any]] | None = None,
        vts: list[dict[str, Any]] | None = None,
    ) -> None:
        self._stress = stress_result or {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}
        self._ulif = ulif_rows or {}
        self._sum20 = sum20 or []
        self._mirror = mirror or []
        self._vts = vts or []

    def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
        return self._stress

    def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
        return self._ulif.get(entry_id, [])

    def sum20_official(self, lemma: str) -> list[dict[str, Any]]:
        return self._sum20

    def sum20_mirror(self, lemma: str) -> list[dict[str, Any]]:
        return self._mirror

    def vts(self, lemma: str) -> list[dict[str, Any]]:
        return self._vts


def test_stress_fallback_order_ulif_sum20_vts_and_disagreement_waits():
    """Defect class: missing ULIF slot ignores СУМ-20/ВТС headers, leaks wrong POS, or hides source disagreement."""
    # 1. Pronoun with ULIF parse_error reads headword and header forms from СУМ-20 mirror; omitted forms stay unresolved.
    vin_mirror = _mirror(
        26323,
        "він",
        "він ВІН, його́ (з прийм. від ньо́го, у ньо́го і т. ін.), займ. особ. 3 ос. одн., ч. 1. Уживається. Джерело: СУМ-20",
    )
    vin_ctx = paradigm.StressContext(
        _MockReaders(mirror=[vin_mirror]), "він", {"state": "unresolved:ulif_entry_unparsed", "candidates": []}
    )
    yoho = vin_ctx.helper("його", "noun:unanim:m:v_rod:pron:pers:3")
    assert yoho["state"] == "marked" and yoho["source"] == "sum20_mirror"
    assert yoho["readings"][0]["reading"] == "його́"
    assert yoho["readings"][0]["evidence"][0].startswith("sum20_mirror_head:sum20_mirror_articles:26323")
    nyoho = vin_ctx.helper("нього", "noun:unanim:m:v_rod:pron:pers:3")
    assert nyoho["state"] == "marked" and nyoho["readings"][0]["reading"] == "ньо́го"
    yomu = vin_ctx.helper("йому", "noun:unanim:m:v_dav:pron:pers:3")
    assert yomu["state"] == "unresolved:ulif_entry_unparsed" and yomu["readings"] == []

    # 2. POS filtering: «вона» pron ignores noun «ВО́НА, и, ж.» in СУМ-20 mirror and reads VTS partition II «вона́».
    vona_mirror = _mirror(20332, "вона", "вона ВО́НА, и, ж. Назва грошових одиниць Кореї. Джерело: СУМ-20")
    vona_vts = _vts(
        46527,
        "вона I в`она-и, ж. Грошова одиниця Кореї. II вон`аїї (з прийм. до неї), займ. особ. 3 ос. Джерело: ВТС",
    )
    vona_ctx = paradigm.StressContext(
        _MockReaders(mirror=[vona_mirror], vts=[vona_vts]),
        "вона",
        {"state": "unresolved:ulif_entry_unparsed", "candidates": []},
    )
    vona_res = vona_ctx.helper("вона", "noun:unanim:f:v_naz:pron:pers:3")
    assert vona_res["state"] == "marked" and vona_res["source"] == "vts"
    assert vona_res["readings"][0]["reading"] == "вона́"

    # 3. Order СУМ-20 official -> СУМ-20 mirror -> ВТС when sources agree.
    agree_ctx = paradigm.StressContext(
        _MockReaders(
            sum20=[_sum20(10, "по́ки", "ПО́КИ. 1. спол. До того часу.")],
            mirror=[_mirror(90708, "поки", "поки ПО́КИ. 1. присл. Зараз. 2. спол. До того часу. Джерело: СУМ-20")],
            vts=[_vts(800, "поки по́ки 1》 присл. Зараз. 2》 спол. До того часу. Джерело: ВТС")],
        ),
        "поки",
        {"state": "unresolved:pos_label_conflict", "candidates": []},
    )
    poky_res = agree_ctx.helper("поки", "conj:subord")
    assert poky_res["state"] == "marked" and poky_res["source"] == "sum20"
    assert poky_res["readings"][0]["reading"] == "по́ки"

    # 4. Redirect article reads only its own headword, never the redirect target after «див.».
    peredi = _mirror(82089, "переді", "переді ПЕ́РЕДІ див. пе́ред. Джерело: СУМ-20")
    peredi_ctx = paradigm.StressContext(
        _MockReaders(mirror=[peredi]), "переді", {"state": "unresolved:ulif_entry_missing", "candidates": []}
    )
    assert peredi_ctx.helper("переді", "prep")["readings"][0]["reading"] == "пе́реді"
    assert peredi_ctx.helper("перед", "prep")["state"] == "unresolved:ulif_entry_missing"

    # 5. Source disagreement waits with empty `readings` (certify invariant) and both readings recorded in `conflicts`.
    conflict_ctx = paradigm.StressContext(
        _MockReaders(
            mirror=[_mirror(69103, "ноутбук", "ноутбук НО́УТБУК, а, ч. Портативний комп'ютер. Джерело: СУМ-20")],
            vts=[_vts(7000, "ноутбук ноутбу́к -а, ч. Портативний комп'ютер. Джерело: ВТС")],
        ),
        "ноутбук",
        {"state": "unresolved:ulif_entry_missing", "candidates": []},
    )
    conf = conflict_ctx.helper("ноутбук", "noun:inanim:m:v_naz")
    assert conf["state"] == "unresolved:dictionary_stress_conflict"
    assert conf["readings"] == []
    assert {(c["reading"], c["source"]) for c in conf["conflicts"]} == {
        ("но́утбук", "sum20_mirror"),
        ("ноутбу́к", "vts"),
    }


def test_ulif_same_entry_multiple_readings_and_plural_numeral_slot():
    """Defect class: same-entry ULIF stress variants flagged unresolved, or cross-entry conflict silently merged."""
    # Single bound ULIF entry printing two stress readings for the same form in the same slot.
    readers = _MockReaders(
        ulif_rows={
            13600: [
                {"id": 101, "form": "дневі", "stressed": "дне́ві", "tags": ["v_mis", "s"], "variant": 1},
                {"id": 102, "form": "дневі", "stressed": "дневі́", "tags": ["v_mis", "s"], "variant": 2},
            ]
        }
    )
    ctx = paradigm.StressContext(readers, "день", {"state": "bound", "ulif_entry_id": 13600})
    res = ctx.helper("дневі", "noun:inanim:m:v_mis")
    assert res["state"] == "marked"
    assert [r["reading"] for r in res["readings"]] == ["дне́ві", "дневі́"]
    assert [r["evidence"] for r in res["readings"]] == [["ulif_forms:101"], ["ulif_forms:102"]]

    # Multiple bound ULIF entries that disagree on the slot must still wait as ambiguous_homograph.
    cross_readers = _MockReaders(
        ulif_rows={
            1: [{"id": 10, "form": "ручки", "stressed": "ру́чки", "tags": ["v_naz", "p"], "variant": 1}],
            2: [{"id": 20, "form": "ручки", "stressed": "ручки́", "tags": ["v_naz", "p"], "variant": 1}],
        }
    )
    cross_ctx = paradigm.StressContext(
        cross_readers,
        "ручка",
        {"state": "bound", "decided_by": "test", "ulif_entry_id": 1, "ulif_entry_ids": [1, 2]},
    )
    assert cross_ctx.helper("ручки", "noun:inanim:p:v_naz")["state"] == "unresolved:ambiguous_homograph"

    # Multiple bound ULIF entries where one entry omits plural/variant forms (зв'язок 83553 + 83554) must still mark.
    partial_readers = _MockReaders(
        ulif_rows={
            83553: [{"id": 10, "form": "зв'язку", "stressed": "зв'язку́", "tags": ["v_mis", "s"], "variant": 1}],
            83554: [
                {"id": 20, "form": "зв'язки", "stressed": "зв'язки́", "tags": ["v_naz", "p"], "variant": 1},
                {"id": 21, "form": "зв'язку", "stressed": "зв'язку́", "tags": ["v_mis", "s"], "variant": 1},
                {"id": 22, "form": "зв'язкові", "stressed": "зв'язко́ві", "tags": ["v_mis", "s"], "variant": 2},
            ],
        }
    )
    partial_ctx = paradigm.StressContext(
        partial_readers,
        "зв'язок",
        {"state": "bound", "decided_by": "test", "ulif_entry_id": 83553, "ulif_entry_ids": [83553, 83554]},
    )
    zv_pl = partial_ctx.helper("зв'язки", "noun:inanim:p:v_naz")
    assert zv_pl["state"] == "marked" and zv_pl["readings"][0]["reading"] == "зв'язки́"
    zv_loc = partial_ctx.helper("зв'язкові", "noun:inanim:m:v_mis")
    assert zv_loc["state"] == "marked" and zv_loc["readings"][0]["reading"] == "зв'язко́ві"

    # Plural-only numeral «два» («двома» VESUM `numr:p:v_oru`, ULIF `['v_oru', 'm']` & `['v_oru', 'f']`).
    dva_readers = _MockReaders(
        ulif_rows={
            57577: [
                {"id": 1, "form": "двома", "stressed": "двома́", "tags": ["v_oru", "m"], "variant": 1},
                {"id": 2, "form": "двома", "stressed": "двома́", "tags": ["v_oru", "f"], "variant": 1},
            ]
        }
    )
    dva_ctx = paradigm.StressContext(dva_readers, "два", {"state": "bound", "ulif_entry_id": 57577})
    dva_res = dva_ctx.helper("двома", "numr:p:v_oru")
    assert dva_res["state"] == "marked" and dva_res["readings"][0]["reading"] == "двома́"


def test_already_read_header_shapes_keep_identical_partitions_and_spans():
    """Defect class: new header rules changing partition output or spans for shapes the code already reads."""
    mirror_cases = [
        (
            "любити",
            _mirror(
                100,
                "любити",
                "любити ЛЮБИ́ТИ, люблю́, лю́биш; мн. лю́блять; недок. 1. Відчувати глибоку прихильність. Джерело: СУМ-20",
            ),
        ),
        (
            "стіл",
            _mirror(
                134865,
                "стіл",
                "стіл СТІЛ¹, стола́ і сто́лу, ч. 1. Вид меблів. СТІЛ², стола́ і сто́лу, ч. 1. Харчування. Джерело: СУМ-20",
            ),
        ),
        (
            "ферма",
            _mirror(
                149265,
                "ферма",
                "ферма ФЕ́РМА¹, и, ж. 1. Приватне підприємство. ФЕ́РМА², и, ж. 1. Споруда. Джерело: СУМ-20",
            ),
        ),
        (
            "книжка",
            _mirror(200, "книжка", "книжка КНИ́ЖКА, и, ж. 1. Зброшуровані аркуші. Джерело: СУМ-20"),
        ),
    ]
    for spelling, src in mirror_cases:
        expected = mirror_partitions(
            {"headword": src["headword"], "article_text": src["article_text"]}, spelling, a1_rules=True
        )
        assert expected, f"fixture must be an already-read mirror shape: {spelling}"
        assert dic.partitions(src, spelling) == expected

    vts_cases = [
        ("день", _vts(1958, "день дня, ч. 1》 Частина доби від сходу до заходу сонця. Джерело: ВТС")),
        (
            "дивитися",
            _vts(
                2075, "дивитися диви́тися дивлюся, дивишся; мн. дивляться; недок. 1》 Спрямовувати погляд. Джерело: ВТС"
            ),
        ),
        (
            "зв'язок",
            _vts(
                190156,
                "зв'язок I зв'`язок-зка, ч., діал. В'язка. II зв'яз`ок-зку, ч. 1》 Спілкування. Джерело: ВТС",
            ),
        ),
        ("капуста", _vts(4928, "капуста капу́ста -и, ж. 1》 Городня рослина. Джерело: ВТС")),
    ]
    for spelling, src in vts_cases:
        expected = vts_partitions(src["article_text"], spelling, a1_rules=True)
        assert expected, f"fixture must be an already-read VTS shape: {spelling}"
        assert dic.partitions(src, spelling) == expected


def test_sum20_official_stressed_headword_and_spaced_sense_markers():
    """Defect class: acute mark in official СУМ-20 headword splits header into definition or misses `1 .` sense markers."""
    apostrof = _sum20(
        1564,
        "АПОСТРОФ",
        "АПО́СТРО́Ф , а, ч. Знак у вигляді коми, який ставиться вгорі після приголосного . "
        "Апостроф в алфавіт не входить (з наук. літ.) .",
    )
    a_parts = dic.partitions(apostrof, "апостроф")
    assert len(a_parts) == 1
    assert a_parts[0]["pos"] == "noun"
    a_senses = dic.senses(apostrof, a_parts[0])["senses"]
    assert len(a_senses) == 1
    assert a_senses[0]["definition"].startswith("Знак у вигляді коми")
    assert not a_senses[0]["definition"].startswith("Ф")

    aktor = _sum20(
        876,
        "АКТОР",
        "АКТО́Р , а, ч. 1 . Професійний виконавець ролей у театральних виставах, кінофільмах і т. ін. "
        "Вискочив і я по тій кладці (І. Нечуй-Левицький) . "
        "2 . перен. Людина, яка показує себе такою, якою вона не є насправді . [ Монтаньяр :] Та годі вам!",
    )
    ak_parts = dic.partitions(aktor, "актор")
    assert len(ak_parts) == 1 and ak_parts[0]["head"] == "акто́р" and ak_parts[0]["pos"] == "noun"
    ak_senses = dic.senses(aktor, ak_parts[0])["senses"]
    assert [(s["sense_id"], s["qualifier"], s["definition"]) for s in ak_senses] == [
        ("s1", "", "Професійний виконавець ролей у театральних виставах, кінофільмах і т. ін."),
        ("s2", "перен.", "Людина, яка показує себе такою, якою вона не є насправді ."),
    ]

    alergiia = _sum20(
        958,
        "АЛЕРГІЯ",
        "АЛЕРГІ́Я , ї, ж. 1 . вет., мед. Підвищена чутливість організму . "
        "2 . перен. Неприйняття кого-, чого-небудь; відраза .",
    )
    al_senses = dic.senses(alergiia, dic.partitions(alergiia, "алергія")[0])["senses"]
    assert [(s["sense_id"], s["qualifier"], s["definition"]) for s in al_senses] == [
        ("s1", "вет., мед.", "Підвищена чутливість організму ."),
        ("s2", "перен.", "Неприйняття кого-, чого-небудь; відраза ."),
    ]


def test_definition_stops_before_speakers_quotes_questions_idioms_and_crossref_numbers():
    """Defect class: speakers, opening quotes, dashes, idioms (◇/△/(1)), or cross-ref numbers leak into definitions."""
    prizvyshche = _mirror(
        108016,
        "прізвище",
        "прізвище ПРІ́ЗВИЩЕ, а, с. Найменування особи, набуте при народженні, що вказує на спорідненість. "
        "“А як тебе зовуть? Я не знаю”. “Яремою” (Т. Шевченко). Джерело: СУМ-20",
    )
    assert dic.senses(prizvyshche, dic.partitions(prizvyshche, "прізвище")[0])["senses"][0]["definition"] == (
        "Найменування особи, набуте при народженні, що вказує на спорідненість."
    )

    sviato = _mirror(
        124794,
        "свято",
        "свято СВЯ́ТО, а, с. 1. Важлива, радісна подія, а також день, коли вона сталася. "
        "[Річард:] Се, Джонатане, маю справжнє свято! (Леся Українка). Джерело: СУМ-20",
    )
    assert dic.senses(sviato, dic.partitions(sviato, "свято")[0])["senses"][0]["definition"] == (
        "Важлива, радісна подія, а також день, коли вона сталася."
    )

    kudy = _mirror(
        46770,
        "куди",
        "куди КУДИ́, присл. 1. пит. Уживається в питальних реченнях зі знач.: у яке місце?, в якому напрямку? "
        "Все йде, все минає – і краю немає (Т. Шевченко). Джерело: СУМ-20",
    )
    assert dic.senses(kudy, dic.partitions(kudy, "куди")[0])["senses"][0]["definition"] == (
        "Уживається в питальних реченнях зі знач.: у яке місце?, в якому напрямку?"
    )

    shchob = _mirror(
        161954,
        "щоб",
        "щоб ЩОБ¹, спол. 1. Входить до складу складених сполучників. (1) Не те щоб..., а...: не так..., як... Джерело: СУМ-20",
    )
    assert dic.senses(shchob, dic.partitions(shchob, "щоб")[0])["senses"][0]["definition"] == (
        "Входить до складу складених сполучників."
    )

    yushka = _mirror(
        162466,
        "юшка",
        "юшка Ю́ШКА, и, ж. 1. Тільки рідина, ніщо. ◇ За сочеви́чну ю́шку продава́ти див. продава́ти. Джерело: СУМ-20",
    )
    assert dic.senses(yushka, dic.partitions(yushka, "юшка")[0])["senses"][0]["definition"] == "Тільки рідина, ніщо."

    yabluko = _mirror(
        162479,
        "яблуко",
        "яблуко Я́БЛУКО, а, с. 1. Рід орнаменту на писанці. △ (1) Ада́мове я́блуко, анат. Джерело: СУМ-20",
    )
    assert dic.senses(yabluko, dic.partitions(yabluko, "яблуко")[0])["senses"][0]["definition"] == (
        "Рід орнаменту на писанці."
    )

    # Cross-reference numbers («ба́тько 1.», «та́ко́ж 1, 2.») must never trigger false sense splits.
    tato = _mirror(
        137819,
        "тато",
        "тато ТА́ТО, а, ч., розм. Те саме, що ба́тько 1. І вчила княгиня [дитину] (Т. Шевченко). Джерело: СУМ-20",
    )
    tato_senses = dic.senses(tato, dic.partitions(tato, "тато")[0])["senses"]
    assert len(tato_senses) == 1 and tato_senses[0]["definition"] == "Те саме, що ба́тько 1."

    tezh = _mirror(
        138090,
        "теж",
        "теж ТЕЖ. 1. присл. Те саме, що та́ко́ж 1, 2. Брати дивували, і мати хвалила теж (Марко Вовчок). "
        "2. част. Уживається для вираження несхвального ставлення. Джерело: СУМ-20",
    )
    tezh_adv = _fit(tezh, "теж", "adv")
    assert len(tezh_adv) == 1
    assert [s["definition"] for s in dic.senses(tezh, tezh_adv[0])["senses"]] == ["Те саме, що та́ко́ж 1, 2."]

    # Lowercase quoted words («прийм. “з”») and grammatical abbreviations («займ. 2-ї», «займ. 3 особи») must not cut early.
    my_src = _mirror(
        54385,
        "ми",
        "ми МИ, нас, займ. 1. Разом з прийм. “з” та оруд. в. означає: я і ще хтось один. "
        "[Перелесник:] Таж ми з тобою товариші (Леся Українка). "
        "2. Уживається замість займ. 2-ї або 3-ї ос. одн. в емоційно-експресивному мовленні. Джерело: СУМ-20",
    )
    my_senses = dic.senses(my_src, dic.partitions(my_src, "ми")[0])["senses"]
    assert [s["definition"] for s in my_senses] == [
        "Разом з прийм. “з” та оруд. в. означає: я і ще хтось один.",
        "Уживається замість займ. 2-ї або 3-ї ос. одн. в емоційно-експресивному мовленні.",
    ]

    ob_src = _mirror(
        69630,
        "об",
        "об ОБ, прийм. 1. Уживається при означенні години (тільки перед голосним). "
        "29 грудня об 11 годині виїхала автомашина (О. Гончар). Джерело: СУМ-20",
    )
    assert dic.senses(ob_src, dic.partitions(ob_src, "об")[0])["senses"][0]["definition"] == (
        "Уживається при означенні години (тільки перед голосним)."
    )

    # An abbreviation followed by a 2+ digit number inside a definition must not cut it early.
    hryvnia = _mirror(
        31000,
        "гривня",
        "гривня ГРИ́ВНЯ, і, ж. 1. Грошова одиниця України, уведена у вересні 1996 р. 100 копійок становлять одну гривню. Джерело: СУМ-20",
    )
    assert dic.senses(hryvnia, dic.partitions(hryvnia, "гривня")[0])["senses"][0]["definition"] == (
        "Грошова одиниця України, уведена у вересні 1996 р. 100 копійок становлять одну гривню."
    )


def test_vts_single_pos_verb_and_soft_adj_headers_not_split_by_sense_pos():
    """Defect class: single-POS VTS verb («давати») or soft-stem adj («домашній») split into bogus homonyms."""
    davaty = _vts(
        1796,
        "давати дава́ти даю, даєш; мин. ч. давав; недок., дати, дам; док. "
        "1》 перех. Передавати від однієї особи до іншої. "
        "2》 наказ. сп. давай з інфін., недок., неперех. Виражає заклик. "
        "3》 наказ. сп. дай у знач. спонук. част. Виражає готовність. Джерело: ВТС",
    )
    parts = dic.partitions(davaty, "давати")
    assert len(parts) == 1
    assert len(_fit(davaty, "давати", "verb")) == 1

    domashnii = _vts(
        2361,
        "домашній дома́шній -я, -є. 1》 Стос. до дому. 2》 у знач. ім. домашні, -ніх, мн. Члени однієї сім'ї. Джерело: ВТС",
    )
    d_parts = dic.partitions(domashnii, "домашній")
    assert len(d_parts) == 1
    assert len(_fit(domashnii, "домашній", "adj")) == 1


def test_official_article_definition_preserves_exact_source_substring_for_digest():
    """Defect class: normalizing stray spaces before punctuation mutates the digest-bound definition substring."""
    apteka = _sum20(
        1579,
        "АПТЕКА",
        "АПТЕ́КА , и, ж. Медично-санітарний заклад, у якому відпускають медичні товари . Аптека була поруч (з газ.) .",
    )
    sense = dic.senses(apteka, dic.partitions(apteka, "аптека")[0])["senses"][0]
    assert sense["definition"] == "Медично-санітарний заклад, у якому відпускають медичні товари ."
    start, end = [int(n) for n in sense["definition_locator"].split("[")[1].rstrip("]").split(":")]
    assert apteka["article_text"][start:end].strip() == sense["definition"]


def test_secondary_meanings_after_sum20_slashes_and_vts_bars():
    """Defect class: secondary meanings after `//` (СУМ-20) or `||` (ВТС) dropped, or quote-only/◇ tails emitted."""
    sik = _mirror(
        136688,
        "сік",
        "сік СІК, со́ку, ч. 1. Рідина в клітинах рослин. Любо глянути на ягоду (М. Коцюбинський); "
        "// Напій з такої рідини, вигот. з ягід, фруктів. Томатний сік (Іван Франко); "
        "// перен. Енергія, сили, які затрачають у праці. Віддали всі соки (П. Грабовський). "
        "// розм. "
        "// у знач. пред. Сьогодні дуже смачно (Леся Українка); "
        "◇ У вла́сному соку́ – окремо. "
        "2. Рідина травних органів. Джерело: СУМ-20",
    )
    sik_senses = dic.senses(sik, dic.partitions(sik, "сік")[0])["senses"]
    assert [(s["sense_id"], s["number"], s["qualifier"], s["definition"]) for s in sik_senses] == [
        ("s1", 1, "", "Рідина в клітинах рослин."),
        ("s1.1", "1.1", "", "Напій з такої рідини, вигот. з ягід, фруктів."),
        ("s1.2", "1.2", "перен.", "Енергія, сили, які затрачають у праці."),
        ("s2", 2, "", "Рідина травних органів."),
    ]
    assert len(sik_senses[1]["illustrations"]) == 1
    assert sik_senses[1]["illustrations"][0]["attribution"] == "Іван Франко"

    zvertannia = _vts(
        4063,
        "звертання зверта́ння -я, с. 1》 Дія за знач. звертати 1). "
        "2》 Вислів, думка, прохання, спрямовані до кого-небудь. "
        "|| лінгв. Слово або сполучення слів, що називають особу, до якої звертається мовець. "
        "|| безос. Джерело: ВТС",
    )
    zv_senses = dic.senses(zvertannia, dic.partitions(zvertannia, "звертання")[0])["senses"]
    assert [(s["sense_id"], s["number"], s["qualifier"], s["definition"]) for s in zv_senses] == [
        ("s1", 1, "", "Дія за знач. звертати 1)."),
        ("s2", 2, "", "Вислів, думка, прохання, спрямовані до кого-небудь."),
        ("s2.1", "2.1", "лінгв.", "Слово або сполучення слів, що називають особу, до якої звертається мовець."),
    ]


def test_header_labels_exclude_variant_government_and_other_part_labels():
    """Defect class: usage labels of variants, forms, government patterns, or other parts shown as the headword's own label."""
    cases = (
        (
            "вулиця",
            "noun",
            _mirror(22322, "вулиця", "вулиця ВУ́ЛИЦЯ (заст. У́ЛИЦЯ), і, ж. 1. Простір між будинками. Джерело: СУМ-20"),
            [],
        ),
        (
            "зелений",
            "adj",
            _vts(4265, "зелений зеле́ний поет. зелен, -а, -е. 1》 Кольору трави. Джерело: ВТС"),
            [],
        ),
        (
            "познайомитися",
            "verb",
            _mirror(
                90427,
                "познайомитися",
                "познайомитися ПОЗНАЙО́МИТИСЯ і розм., рідко ПОЗНАКО́МИТИСЯ, млюся, мишся; мн. познайо́мляться. "
                "Док. до знайо́митися. Джерело: СУМ-20",
            ),
            [],
        ),
        (
            "поснідати",
            "verb",
            _mirror(
                96411,
                "поснідати",
                "поснідати ПОСНІ́ДАТИ, аю, аєш, док., без прям. дод., розм., що. Поїсти вранці. Джерело: СУМ-20",
            ),
            [],
        ),
        (
            "в",
            "prep",
            _mirror(
                10936,
                "в",
                "в В¹, невідм., с. Літера. В² (У), рідко УВ – із знах. в.; ц-с., уроч. ВО, рідко ВВІ (УВІ́) – із знах. в.; прийм. "
                "1. Уживається на позначення місця. Джерело: СУМ-20",
            ),
            [],
        ),
        (
            "донька",
            "noun",
            _vts(2391, "донька до́нька -и, ж., розм. Те саме, що дочка. Джерело: ВТС"),
            ["розм."],
        ),
    )
    for lemma, pos, source, expected_labels in cases:
        parts = _fit(source, lemma, pos)
        assert len(parts) == 1, lemma
        labels = dic.senses(source, parts[0])["header"]["labels"]
        assert [item["label"] for item in labels] == expected_labels, lemma
        for item in labels:
            start, end = [int(n) for n in item["locator"].split("[")[1].rstrip("]").split(":")]
            assert source["article_text"][start:end] == item["label"]


def test_explicit_partition_reads_period_redirect_unnumbered_mirror_and_crossref_vts():
    """Defect class: explicit_partition returns None on period/redirect/distinct-stress mirror headers or VTS cross-ref Romans."""
    ni = _mirror(
        69342,
        "ні",
        "ні НІ¹, част. 1. Заперечення. НІ². 1. присудк. сл. Немає. НІ³, спол. 1. Повторюється. Джерело: СУМ-20",
    )
    assert dic.explicit_partition(ni, "ні", "НІ¹") is not None
    assert dic.explicit_partition(ni, "ні", "НІ³") is not None
    assert dic.explicit_partition(ni, "ні", "НІ⁴") is None

    u = _mirror(
        143528,
        "у",
        "у У¹, невідм., с. Літера. У² (В), рідко УВ, УВІ́ див. в². У³, виг. Виражає почуття. Джерело: СУМ-20",
    )
    u2 = dic.explicit_partition(u, "у", "У²")
    assert u2 is not None and u2["pos"] == "redirect" and u2["redirect_to"] == "в" and u2["redirect_homonym"] == "²"

    vykh = _mirror(
        18211,
        "виходити",
        "виходити ВИ́ХОДИТИ¹ див. вихо́джувати¹. ВИ́ХОДИТИ² див. вихо́джувати². "
        "ВИХО́ДИТИ, джу, диш, недок. 1. Іти назовні. Джерело: СУМ-20",
    )
    v_part = dic.explicit_partition(vykh, "виходити", "ВИХО́ДИТИ")
    assert v_part is not None and v_part["head"] == "вихо́дити"

    kyianka = _mirror(41479, "киянка", "киянка КИЯ́НКА¹ див. кия́ни. КИЯ́НКА², и, ж. Молоток. Джерело: СУМ-20")
    k1 = dic.explicit_partition(kyianka, "киянка", "¹")
    assert k1 is not None and k1["pos"] == "redirect" and k1["redirect_to"] == "кияни"
    assert dic.explicit_partition(kyianka, "киянка", "КИЯ́НКА¹") is not None
    assert dic.explicit_partition(kyianka, "киянка", "КИЯНКА¹") is not None

    zakh = _vts(
        3949,
        "західний I зах`ідний-а, -е. 1》 Стос. до заходу (див. захід III 3)). "
        "II з`ахідний-а, -е. Прикм. до захід I; прот. східний. Джерело: ВТС",
    )
    z2 = dic.explicit_partition(zakh, "західний", "II")
    assert z2 is not None and z2["head"] == "за́хідний"
    assert dic.explicit_partition(zakh, "західний", "IX") is None
    assert dic.explicit_partition(zakh, "західний", "article") is None


def test_lowercase_insert_definition_parsed_while_truncated_senses_stay_blank():
    """Defect class: lowercase parenthetical definition after «у знач. вставн. сл.» blank, or truncated senses given fake definitions."""
    dyv = _vts(
        2075,
        "дивитися диви́тися дивлюся, дивишся; недок. 1》 Спрямовувати погляд. "
        "2》 1 ос. теп. ч. дивлюсь, дивимось, у знач. вставн. сл. помічаю, помічаємо; бачу, бачите. Джерело: ВТС",
    )
    dyv_senses = dic.senses(dyv, _fit(dyv, "дивитися", "verb")[0])["senses"]
    assert dyv_senses[1]["qualifier"] == "1 ос. теп. ч. дивлюсь, дивимось, у знач. вставн. сл."
    assert dyv_senses[1]["definition"] == "помічаю, помічаємо; бачу, бачите."

    # Genuinely truncated store senses without a definition must stay blank so the compiler holds them.
    dumaty = _vts(
        2652,
        "думати ду́мати -аю, -аєш, недок. 1》 Розмірковувати. 2》 зі спол. що. || на кого, розм. Вважати винним. Джерело: ВТС",
    )
    assert dic.senses(dumaty, _fit(dumaty, "думати", "verb")[0])["senses"][1]["definition"] == ""

    laska = _mirror(
        48615,
        "ласка",
        "ласка ЛА́СКА¹, и, ж. 1. Доброзичливе ставлення. 2. у знач. присл. ла́скою. 3. Милування. Джерело: СУМ-20",
    )
    assert dic.senses(laska, dic.partitions(laska, "ласка")[0])["senses"][1]["definition"] == ""


def test_stress_context_handles_capitalized_ulif_inanimate_acc_and_pronoun_refs():
    """Defect class: capitalized ULIF forms, inanimate accusative on animate ULIF, or standalone pronoun refs left unresolved."""
    # 1. Capitalized ULIF holiday paradigm («Великдень») transfers stress cleanly to lowercase VESUM forms.
    vel_readers = _MockReaders(
        ulif_rows={
            32643: [{"id": 1, "form": "Великодня", "stressed": "Вели́кодня", "tags": ["v_rod", "s"], "variant": 1}]
        }
    )
    vel_ctx = paradigm.StressContext(vel_readers, "великдень", {"state": "bound", "ulif_entry_id": 32643})
    vel_res = vel_ctx.helper("великодня", "noun:inanim:m:v_rod")
    assert vel_res["state"] == "marked" and vel_res["readings"][0]["reading"] == "вели́кодня"

    # 2. Inanimate noun accusative reads bound ULIF nominative when ULIF tags the noun animate («круасан»).
    krua_readers = _MockReaders(
        ulif_rows={
            105158: [
                {"id": 10, "form": "круасани", "stressed": "круаса́ни", "tags": ["v_naz", "p"], "variant": 1},
                {"id": 11, "form": "круасанів", "stressed": "круаса́нів", "tags": ["v_zna", "p"], "variant": 1},
            ]
        }
    )
    krua_ctx = paradigm.StressContext(krua_readers, "круасан", {"state": "bound", "ulif_entry_id": 105158})
    krua_res = krua_ctx.helper("круасани", "noun:inanim:p:v_zna")
    assert krua_res["state"] == "marked" and krua_res["readings"][0]["reading"] == "круаса́ни"

    # 3. Standalone pronoun form citing its lemma («чому» → «від що») resolves stress; non-citing articles do not.
    chomu_mir = _mirror(
        157376,
        "чому",
        "чому ЧОМУ́. 1. займ., дав. відм. від що 1. 2. у знач. присл. Питання про причину. Джерело: СУМ-20",
    )

    class _ByLemmaReaders(_MockReaders):
        def __init__(self, mirror_by_lemma: dict[str, list[dict[str, Any]]], **kwargs: Any) -> None:
            super().__init__(**kwargs)
            self._m = mirror_by_lemma

        def sum20_mirror(self, lemma: str) -> list[dict[str, Any]]:
            return self._m.get(lemma, [])

    shcho_ctx = paradigm.StressContext(
        _ByLemmaReaders({"чому": [chomu_mir]}), "що", {"state": "unresolved:pos_label_conflict", "candidates": []}
    )
    chomu_res = shcho_ctx.helper("чому", "noun:inanim:n:v_dav:pron:int:rel")
    assert chomu_res["state"] == "marked" and chomu_res["readings"][0]["reading"] == "чому́"

    # 4. Unparsed pronoun («ніхто») consults its own СУМ-20 header even when bare lookup is ambiguous_homograph.
    nikhto_mir = _mirror(
        69574,
        "ніхто",
        "ніхто НІХТО́, ніко́го, ніко́му (з прийм. ні з ким), займ. запереч. 1. Ні одна людина. Джерело: СУМ-20",
    )
    nikhto_ctx = paradigm.StressContext(
        _ByLemmaReaders(
            {"ніхто": [nikhto_mir]},
            stress_result={"state": "unresolved", "reason": "ambiguous_homograph", "readings": []},
        ),
        "ніхто",
        {"state": "unresolved:ulif_entry_unparsed", "candidates": []},
    )
    nikomu_res = nikhto_ctx.helper("нікому", "noun:anim:m:v_dav:pron:neg")
    assert nikomu_res["state"] == "marked" and nikomu_res["readings"][0]["reading"] == "ніко́му"


def test_subsense_fails_closed_on_multisentence_quotations_labels_and_dialogue_dashes():
    """Defect class: multi-sentence quotation after predicate `// у знач.`, `// Образно.`, or `?`/`!` before a dash emitted as definition."""
    khodyty = _mirror(
        152865,
        "ходити",
        "ходити ХОДИ́ТИ, ходжу́, хо́диш; недок. "
        "1. Ступаючи ногами, пересуватися. Він ходив по хаті (Іван Франко). "
        "// у знач. присудк. сл. Не можна, не слід. Дмитрик чує, що так погано чинити (М. Коцюбинський). "
        "// у знач. присудка. Уживається перев. на позначення негативних дій. Такий собі вже той (М. Рильський). "
        "// Образно. Сонце правди засяє (Т. Шевченко). "
        "// розм. Де ти був? – запитав Іван (Панас Мирний). "
        "// Бувати скрізь; мандрувати. Довго ходив по світу (М. Коцюбинський). Джерело: СУМ-20",
    )
    kh_senses = dic.senses(khodyty, dic.partitions(khodyty, "ходити")[0])["senses"]
    assert [(s["sense_id"], s["definition"]) for s in kh_senses] == [
        ("s1", "Ступаючи ногами, пересуватися."),
        ("s1.1", "Бувати скрізь; мандрувати."),
    ]

    prokholodno = _mirror(
        107457,
        "прохолодно",
        "прохолодно ПРОХОЛО́ДНО. Присл. до прохоло́дний. "
        "Під грушею прохолодно блищав “Москвич” (Григір Тютюнник); "
        "// у знач. пред. Хата як квітник. Чисто, ясно, прохолодно (Ганна Барвінок); "
        "В сінях було темно і прохолодно (В. Підмогильний). Джерело: СУМ-20",
    )
    pr_senses = dic.senses(prokholodno, dic.partitions(prokholodno, "прохолодно")[0])["senses"]
    assert [(s["sense_id"], s["definition"]) for s in pr_senses] == [("s1", "Присл. до прохоло́дний.")]

    vts_colloc = _vts(
        4634,
        "зустріти зустр`іти -іну, -інеш, док. "
        "1》 Побачити кого-небудь, ідучи назустріч. "
        "|| перен., у сполуч. зі сл. свято, Новий рік і т. ін. Здійснювати певні заходи. "
        "|| що за ким – вважати властивим. Знаю я вас ірон. — уживається як вияв сумніву. Джерело: ВТС",
    )
    vc_senses = dic.senses(vts_colloc, dic.partitions(vts_colloc, "зустріти")[0])["senses"]
    assert [(s["sense_id"], s["definition"]) for s in vc_senses] == [
        ("s1", "Побачити кого-небудь, ідучи назустріч."),
    ]


def test_subsense_keeps_non_predicate_grammar_labels_with_illustrations():
    """Defect class: `// у знач. ім.` and `// безос.` definitions followed by attributed quotations dropped by over-broad qualifier guard."""
    syniy = _mirror(
        126682,
        "синій",
        "синій СИ́НІЙ, я, є. "
        "1. Який має забарвлення одного з основних кольорів спектра – середній між голубим і фіолетовим. "
        "// у знач. ім. си́нє, нього, с. Синій колір. Попереду жінка в сірому, а за нею жінка в синьому (М. Коцюбинський); "
        "Вона малює піч синім і червоним (Ю. Яновський). Джерело: СУМ-20",
    )
    sy_senses = dic.senses(syniy, dic.partitions(syniy, "синій")[0])["senses"]
    assert len(sy_senses) == 2
    assert sy_senses[1]["sense_id"] == "s1.1"
    assert sy_senses[1]["qualifier"] == "у знач. ім. си́нє, нього, с."
    assert sy_senses[1]["definition"] == "Синій колір."
    assert [i["attribution"] for i in sy_senses[1]["illustrations"]] == ["М. Коцюбинський", "Ю. Яновський"]

    novyi = _mirror(
        68727,
        "новий",
        "новий НОВИ́Й, а́, е́. "
        "1. Який недавно виник, з'явився, не існував раніше. "
        "// у знач. ім. нове́, во́го, с. Те, що недавно з'явилося, раніше не було відоме. "
        "[Любов:] Що ж там нового у нас за сей час? (Леся Українка); "
        "Завжди рани дістає колишнє, Як нове бере свої права (М. Рильський). Джерело: СУМ-20",
    )
    nv_senses = dic.senses(novyi, dic.partitions(novyi, "новий")[0])["senses"]
    assert len(nv_senses) == 2
    assert nv_senses[1]["sense_id"] == "s1.1"
    assert nv_senses[1]["qualifier"] == "у знач. ім. нове́, во́го, с."
    assert nv_senses[1]["definition"] == "Те, що недавно з'явилося, раніше не було відоме."
    assert [i["attribution"] for i in nv_senses[1]["illustrations"]] == ["Леся Українка", "М. Рильський"]

    hovoryty = _mirror(
        29738,
        "говорити",
        "говорити ГОВОРИ́ТИ, ворю́, во́риш, недок. "
        "1. Мати здатність висловлювати думки, почуття; володіти мовою. "
        "2. що, про що і без дод. Усно висловлювати думки, погляди; розповідати про що-небудь; казати. "
        "// безос., у формі 3 ос. мн. Про чутки, сформовану думку; кажуть. "
        "Говорять, що матері сльози гарячі І тверде міцне каміння проймають (Леся Українка); "
        "Про Русевича говорять як про людину, що здатна забути про невідкладні справи (Ю. Шовкопляс). Джерело: СУМ-20",
    )
    hv_senses = dic.senses(hovoryty, dic.partitions(hovoryty, "говорити")[0])["senses"]
    s2_1 = next(s for s in hv_senses if s["sense_id"] == "s2.1")
    assert s2_1["qualifier"] == "безос., у формі 3 ос. мн."
    assert s2_1["definition"] == "Про чутки, сформовану думку; кажуть."
    assert [i["attribution"] for i in s2_1["illustrations"]] == ["Леся Українка", "Ю. Шовкопляс"]


def test_header_stress_fallback_enforces_full_header_aspect_and_blocks_cross_aspect_leak():
    """Defect class: verb `; мн. ...; недок.` loses its aspect label and leaks stress into a perfective or conflict slot."""
    lovyty = _mirror(
        50000,
        "ловити",
        "ловити ЛОВИ́ТИ, ловлю́, ло́виш; мн. ло́влять; недок. 1. Намагатися схопити. Джерело: СУМ-20",
    )
    assert dic.header_stress_forms(lovyty, "ловити", "verb", "perf") == {}
    imperf_forms = dic.header_stress_forms(lovyty, "ловити", "verb", "imperf")
    assert "ловлю" in imperf_forms and imperf_forms["ловлю"]["readings"][0]["reading"] == "ловлю́"

    conflict_ctx = paradigm.StressContext(
        _MockReaders(mirror=[lovyty]), "ловити", {"state": "unresolved:aspect_label_conflict", "candidates": []}
    )
    assert conflict_ctx.helper("ловлю", "verb:perf:futr:s:1")["state"] == "unresolved:aspect_label_conflict"
    assert conflict_ctx.helper("ловлю", "verb:imperf:pres:s:1")["state"] == "marked"

    # Biaspectual verb («недок. і док.») fits both aspects; «Док. до ...» fits only perf.
    org = _mirror(
        75000,
        "організувати",
        "організувати ОРГАНІЗУВА́ТИ, у́ю, у́єш, недок. і док. 1. Створювати, засновувати. Джерело: СУМ-20",
    )
    assert "організувати" in dic.header_stress_forms(org, "організувати", "verb", "imperf")
    assert "організувати" in dic.header_stress_forms(org, "організувати", "verb", "perf")

    posp = _mirror(
        96543,
        "поспілкуватися",
        "поспілкуватися ПОСПІЛКУВА́ТИСЯ, уюся, уєшся. Док. до спілкува́тися. Джерело: СУМ-20",
    )
    assert "поспілкуватися" in dic.header_stress_forms(posp, "поспілкуватися", "verb", "perf")
    assert dic.header_stress_forms(posp, "поспілкуватися", "verb", "imperf") == {}

    # Unlabeled verb partition must not supply stress for a verb slot with explicit aspect.
    unlabeled = _mirror(99999, "ходити", "ходити ХОДИ́ТИ, ходжу́, хо́диш. 1. Пересуватися. Джерело: СУМ-20")
    assert dic.header_stress_forms(unlabeled, "ходити", "verb", "perf") == {}


def test_subsense_inherits_parent_singular_only_restriction_unless_overridden():
    """Defect class: emitting `s1.1` drops parent `тільки одн.`, withdrawing card-wide singularia_tantum plural dash."""
    moloko = _mirror(
        55091,
        "молоко",
        "молоко МОЛОКО́, а́, с. 1. тільки одн. Біла рідина. "
        "// Сік деяких рослин. "
        "// тільки мн. Риб'ячі залози. Джерело: СУМ-20",
    )
    block = dic.senses(moloko, dic.partitions(moloko, "молоко")[0])
    s1, s1_1, s1_2 = block["senses"]
    assert s1["singular_only"] and s1_1["singular_only"] == s1["singular_only"]
    assert s1_2["plural_only"] and s1_2["singular_only"] == []

    # Without the plural-only sub-sense, card-wide singularia_tantum holds across s1 and s1.1.
    moloko_sg = _mirror(
        55092,
        "молоко",
        "молоко МОЛОКО́, а́, с. 1. тільки одн. Біла рідина. // Сік деяких рослин. Джерело: СУМ-20",
    )
    sg_block = dic.senses(moloko_sg, dic.partitions(moloko_sg, "молоко")[0])
    nr = compiler.number_restriction(sg_block)
    assert nr["card_wide"] is True and nr["uncovered"] == []


def test_mirror_quotations_stop_before_unmarked_set_phrases_without_dropping_real_quotes():
    """Defect class: СУМ-20 set phrases without ◇ leak into sense illustrations, or lookalike quotations cut early."""
    cases = (
        (
            "пити",
            _mirror(
                85926,
                "пити",
                "пити ПИ́ТИ, п'ю, п'єш, недок. 1. Убирати вологу. "
                "Пили поля жагучі вологу свіжу (М. Рильський). "
                "(1) Пи́ти (випива́ти) / ви́пити хильце́м – ковтати. Він став пити хильцем (І. Микитенко). Джерело: СУМ-20",
            ),
            "s1",
            ["М. Рильський"],
        ),
        (
            "один",
            _mirror(
                73393,
                "один",
                "один ОДИ́Н, одного́, числ. 1. Назва числа 1. "
                "// Весь час; постійно. Півник одно роззявляє дзьоба (І. Вирган). "
                "Бода́й тобі́ ру́ки і но́ги полама́ло! див. полама́ти. "
                "Він мовчав (І. Нечуй-Левицький). Джерело: СУМ-20",
            ),
            "s1.1",
            ["І. Вирган"],
        ),
        (
            "прилітати",
            _mirror(
                101340,
                "прилітати",
                "прилітати ПРИЛІТА́ТИ, а́ю, а́єш, недок. 1. З'являтися. "
                "У пункті (1) закону йдеться про право (І. Франко). "
                "Про цей випадок див. примітку; див. далі (Т. Шевченко). "
                "До мене часто гість непевний приліта́ (Леся Українка). Джерело: СУМ-20",
            ),
            "s1",
            ["І. Франко", "Т. Шевченко", "Леся Українка"],
        ),
        (
            "пити",
            _vts(
                85926,
                "пити пи́ти п'ю, п'єш, недок. 1》 Убирати вологу. "
                "Пили поля жагучі вологу свіжу (М. Рильський). "
                "(1) Пи́ти хильце́м – ковтати. Він став пити хильцем (І. Микитенко). Джерело: ВТС",
            ),
            "s1",
            ["М. Рильський", "І. Микитенко"],
        ),
        (
            "ще",
            _mirror(
                161765,
                "ще",
                "ще ЩЕ, присл. 1. Уживається для підсилення. "
                "Хай іде, куди хоче (Григорій Тютюнник). "
                "(1) [А та] ще й; А ще – уживається для вираження докору. "
                "Скорпіоном язик твій був нам (Леся Українка). Джерело: СУМ-20",
            ),
            "s1",
            ["Григорій Тютюнник"],
        ),
        (
            "мова",
            _sum20(
                89,
                "МОВА",
                "МО́ВА , и, ж. 1 . Засіб спілкування . "
                "Він розумів мову очей (М. Коцюбинський) ; "
                "Дар мо́ви (сло́ва) див. дар ; (2) Канцеля́рська мо́ва – суха, невиразна . "
                "Діловод звик до канцелярської мови (Б. Антоненко-Давидович) .",
            ),
            "s1",
            ["М. Коцюбинський"],
        ),
    )
    for lemma, src, sense_id, expected_attrs in cases:
        block = dic.senses(src, dic.partitions(src, lemma)[0])
        sense = next(s for s in block["senses"] if s["sense_id"] == sense_id)
        assert [q["attribution"] for q in sense["illustrations"]] == expected_attrs, (lemma, src["table"])


def test_definition_damaged_detects_mirror_case_number_mismatch_and_ignores_participles():
    """Defect class: mirror splice case/number mismatch escapes damage check while valid participle+instrumental must pass."""
    analyses_map = {
        "складного": [{"pos": "adj", "tags": "adj:m:v_rod"}, {"pos": "adj", "tags": "adj:n:v_rod"}],
        "реченнями": [{"pos": "noun", "tags": "noun:inanim:p:v_oru"}],
        "сурядними": [{"pos": "adj", "tags": "adj:p:v_oru"}],
        "передану": [{"pos": "adj", "tags": "adj:f:v_zna:adjp:pasv:perf"}],
        "жестами": [{"pos": "noun", "tags": "noun:inanim:p:v_oru"}],
    }

    def fake_analyses(word: str) -> list[dict[str, str]]:
        return analyses_map.get(word, [])

    damaged = (
        "Виражає протиставний зв'язок між сурядними частинами складного реченнями або однорідними членами речення."
    )
    clean_vts = "Виражає протиставний зв'язок між сурядними реченнями або однорідними членами речення."
    participle_ok = "Сприймати інформацію, передану жестами."

    assert (
        dic.definition_damaged(damaged, source_table="sum20_mirror_articles", analyses=fake_analyses)
        == "case_number_mismatch"
    )
    assert dic.definition_damaged(clean_vts, source_table="sum20_mirror_articles", analyses=fake_analyses) is None
    assert dic.definition_damaged(clean_vts, source_table="slovnyk_me_entries", analyses=fake_analyses) is None
    assert dic.definition_damaged(participle_ok, source_table="sum20_mirror_articles", analyses=fake_analyses) is None


def test_vts_primary_sense_pos_splits_conj_and_adv_without_splitting_derived_adv():
    """Defect class: VTS multi-POS entries lump distinct primary POS senses into one partition and hide the second POS."""
    prote_vts = {
        "table": "slovnyk_me_entries",
        "id": 9669,
        "sha256": "a" * 64,
        "article_text": (
            "проте проте́ 1》 спол., також у сполуч. зі спол. а, та. Виражає протиставний зв'язок між "
            "сурядними реченнями; але, та, однак. || За наявності допустового сполучника – все ж. "
            "2》 присл., у знач. вставн. сл. Незважаючи на це, все ж, все-таки. "
            "Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
        ),
    }
    parts = dic.partitions(prote_vts, "проте")
    assert [(p["partition"], p["pos"]) for p in parts] == [("s1", "conj"), ("s2", "adv")]
    assert [s["sense_id"] for s in dic.senses(prote_vts, parts[0])["senses"]] == ["s1", "s1.1"]
    assert [s["sense_id"] for s in dic.senses(prote_vts, parts[1])["senses"]] == ["s2"]

    exp_s1 = dic.explicit_partition(prote_vts, "проте", "s1")
    exp_s2 = dic.explicit_partition(prote_vts, "проте", "s2")
    assert exp_s1 is not None and exp_s1["pos"] == "conj"
    assert exp_s2 is not None and exp_s2["pos"] == "adv"
    assert dic.explicit_partition(prote_vts, "проте", "s9") is None
    assert dic.explicit_partition(prote_vts, "проте", "article") is None

    # Derived POS + `у знач.` shift stays one `article` partition (preserves pilot `добре`).
    dobre_vts = {
        "table": "slovnyk_me_entries",
        "id": 2215,
        "sha256": "b" * 64,
        "article_text": (
            "добре до́бре 1》 Присл. до добрий. 2》 присл., розм. Дуже, вельми. "
            "3》 у знач. част. Уживається на означення згоди. "
            "Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
        ),
    }
    dobre_parts = dic.partitions(dobre_vts, "добре")
    assert len(dobre_parts) == 1 and dobre_parts[0]["partition"] == "article"


def test_defect1_perfective_sense_classification_excludes_imperf_wording_and_allows_perf_leads():
    """Defect class (Point 1): combined-article imperfective wording, «Док. до», or «тільки недок.» passes as a perfective lead."""
    vesum = {
        "придбавати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "подавати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "зближатися": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "сходитися": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "з'являтися": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "знайомити": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "дзвонити": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "почати": [{"pos": "verb", "tags": "verb:perf:inf"}],
        "пересуватися": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "поїсти": [{"pos": "verb", "tags": "verb:perf:inf"}],
        "з'їсти": [{"pos": "verb", "tags": "verb:perf:inf"}],
        "навчити": [{"pos": "verb", "tags": "verb:perf:inf"}],
        "підказати": [{"pos": "verb", "tags": "verb:perf:inf"}],
    }

    def fake_analyses(word: str) -> list[dict[str, str]]:
        return vesum.get(word, [])

    # Explicitly tagged only-imperfective sense must be excluded from perfective presentation.
    assert (
        dic.classify_perfective_sense(
            {"definition": "Придбавати за гроші.", "qualifier": "тільки недок."},
            analyses=fake_analyses,
            is_combined_article=True,
        )
        == "imperfective_only"
    )
    # Combined-article literal imperfective wordings & «Док. до» redirects cannot lead a perfective card.
    for defn, qual in (
        ("Придбавати за гроші.", ""),  # купити
        ("З'являтися де-небудь, пересуваючись у повітрі.", ""),  # прилетіти
        ("З'являтися на світ під час пологів.", ""),  # народитися
        ("Зближатися, сходитися один з одним, рухаючись навпроти.", ""),  # зустрітися
        ("Подавати допомогу кому-небудь.", ""),  # допомогти
        ("Док. до знайо́мити і знако́мити.", ""),  # познайомити
        ("Док. до дзвони́ти.", ""),  # подзвонити
    ):
        assert (
            dic.classify_perfective_sense(
                {"definition": defn, "qualifier": qual},
                analyses=fake_analyses,
                is_combined_article=True,
            )
            == "imperfective"
        ), defn

    # Particle usage («дай» у знач. спонук. част.) is non-verbal, never a perfective verb lead.
    assert (
        dic.classify_perfective_sense(
            {"definition": "Виражає власну готовність.", "qualifier": "наказ. сп. дай, у знач. спонук. част."},
            analyses=fake_analyses,
            is_combined_article=True,
        )
        == "non_verbal"
    )

    # Sourced perfective leads (піти, поснідати, порадити) pass with VESUM perfective evidence.
    for defn in (
        "Почати пересуватися, рухатися, міняти місце в просторі.",  # піти (phase governor + imperf complement)
        "Поїсти вранці, з'їсти сніданок.",  # поснідати
        "Навчити, підказати, як треба діяти.",  # порадити
    ):
        assert (
            dic.classify_perfective_sense(
                {"definition": defn, "qualifier": ""},
                analyses=fake_analyses,
                is_combined_article=False,
            )
            == "perfective"
        ), defn


def test_defect2_inflection_endings_never_become_government_while_genuine_government_stays():
    """Defect class (Point 2): pronoun header inflections («ЩО¹, чого́») or substantivized endings («вели́ке, кого, с.») parsed as government."""
    # 1. Substantivized neuter ending «вели́ке, кого, с.» must not produce government.
    velykyi = _mirror(
        13054,
        "великий",
        "великий ВЕЛИ́КИЙ, а, е. 1. Значний за розмірами. "
        "// у знач. ім. вели́ке, кого, с. Щось значуще, величне. Джерело: СУМ-20",
    )
    v_block = dic.senses(velykyi, _fit(velykyi, "великий", "adj")[0])
    sub = next(s for s in v_block["senses"] if "вели́ке" in s["qualifier"])
    assert sub["government"] == []
    assert dic.stripped_inflection_government(sub["qualifier"], 0, len(sub["qualifier"]), is_header=False)

    # 2. Pronoun header own genitive «ЩО¹, чого́» and «ХТО¹, кого́» must not produce header government.
    shcho = _mirror(
        161890,
        "що",
        "що ЩО¹, чого́, дав. чому́, оруд. чим, місц. на чо́му (на чім); після прийм. на, за, у (в), про, "
        "через з наголосом на прийм. (на́що, за́що, уві́що), займ. пит. і віднос. 1. Питання про неістоту. Джерело: СУМ-20",
    )
    s_block = dic.senses(shcho, _fit(shcho, "що", "pron")[0])
    assert s_block["header"]["government"] == []
    assert dic.stripped_inflection_government(
        s_block["header"]["text"], 0, len(s_block["header"]["text"]), is_header=True
    )

    # 3. Conjunction note «із спол. що» is not government.
    dobre_adv = _mirror(
        29412,
        "добре",
        "добре ДО́БРЕ. 1. Присл. до до́брий. // у знач. присудк. сл., перев. із спол. що. Гарно, вдало. Джерело: СУМ-20",
    )
    d_block = dic.senses(dobre_adv, _fit(dobre_adv, "добре", "adv")[0])
    assert all(s["government"] == [] for s in d_block["senses"])

    # 4. Genuine controls stay intact, including same-surface question in a governed complement («до кого, до чого»).
    liubyty = _mirror(
        50393,
        "любити",
        "любити ЛЮБИ́ТИ, люблю́, лю́биш, недок., кого, що. 1. Почувати глибоку відданість. Джерело: СУМ-20",
    )
    l_block = dic.senses(liubyty, _fit(liubyty, "любити", "verb")[0])
    assert [g["frame"] for g in l_block["header"]["government"]] == ["кого, що"]

    dobryi = _mirror(
        29413,
        "добрий",
        "добрий ДО́БРИЙ, а, е. 1. Який доброзичливо ставиться до людей. // до кого, до чого. Прихильний. Джерело: СУМ-20",
    )
    dob_block = dic.senses(dobryi, _fit(dobryi, "добрий", "adj")[0])
    assert [g["frame"] for g in dob_block["senses"][1]["government"]] == ["до кого, до чого"]


def test_defect5_pravopys25_preposition_case_truncated_mirror_and_allowlisted_phrases():
    """Defect class (Point 5): «з знахідним» wording violates Правопис 2019 § 25, truncated mirror preps pass undamaged, or phrases leak borrowed wording."""
    # 1. Правопис 2019 § 25: «зі знахідним», never «з знахідним»; «з родовим / орудним / місцевим» stay «з».
    pid_vts = _vts(
        9787,
        "під I -а, ч. Нижня частина печі. II піді, підо, прийм., із особ. займ. «я» підо мною. "
        "1》 із знах. і оруд. в. Уживається для означення особи або предмета. "
        "2》 із знах. в. Уживається при позначенні наближення. Джерело: ВТС",
    )
    pid_parts = _fit(pid_vts, "під", "prep")
    assert len(pid_parts) == 1 and pid_parts[0]["partition"] == "II"
    assert len(_fit(pid_vts, "під", "pron")) == 0
    pid_senses = dic.senses(pid_vts, pid_parts[0])["senses"]
    assert pid_senses[0]["government"][0]["reading"] == "зі знахідним і орудним відмінками"
    assert pid_senses[1]["government"][0]["reading"] == "зі знахідним відмінком"
    assert all("з знахідним" not in (g.get("reading") or "") for s in pid_senses for g in s["government"])

    # 2. Truncated СУМ-20 mirror preposition senses recognized from source structure (dangling `;`,
    #    empty sense body before sibling senses/multi-case split, or VTS `: а)` sub-clause continuation),
    #    while a complete single-sense mirror preposition («Уживається на позначення місця.») stays undamaged.
    trunc_pid = "Уживається при означенні особи, предмета і т. ін."
    trunc_na = "Уживається при позначенні предмета;"
    trunc_v = "Уживається на позначення предмета, місця, простору."
    trunc_pry = "Уживається з позначенням предмета, місця, простору."
    vts_v = "Уживається на означення предмета, місця, простору: а) всередину якого, куди спрямована дія (знах. в.)."
    vts_pry = "Уживається з позначенням предмета, місця, простору: а) біля, поблизу якого щось відбувається."
    assert (
        dic.definition_damaged(trunc_pid, source_table="sum20_mirror_articles", sense_tail=";", multi_case=True)
        == "truncated_preposition_definition"
    )
    assert dic.definition_damaged(trunc_na, source_table="sum20_mirror_articles") == "truncated_preposition_definition"
    assert (
        dic.definition_damaged(trunc_v, source_table="sum20_mirror_articles", vts_definitions={vts_v})
        == "truncated_preposition_definition"
    )
    assert (
        dic.definition_damaged(trunc_pry, source_table="sum20_mirror_articles", vts_definitions={vts_pry})
        == "truncated_preposition_definition"
    )
    assert (
        dic.definition_damaged(trunc_v, source_table="sum20_mirror_articles", sense_tail="", multi_case=True)
        == "truncated_preposition_definition"
    )
    assert (
        dic.definition_damaged(
            "Уживається на позначення місця.",
            source_table="sum20_mirror_articles",
            sense_tail="",
            multi_case=False,
        )
        is None
    )
    assert (
        dic.definition_damaged(
            "Уживається на позначення великої кількості.",
            source_table="sum20_mirror_articles",
            is_preposition=False,
            sense_tail="",
            multi_case=True,
        )
        is None
    )
    assert (
        dic.definition_damaged(
            "Уживається на позначення місця; коло, близько, недалеко.",
            source_table="sum20_mirror_articles",
            sense_tail=" Ти знаєш.. (І. Котляревський).",
            multi_case=False,
        )
        is None
    )
    # Compiler-path negative control: a complete unillustrated single-case mirror preposition gloss («біля»)
    # followed by an illustrated sibling must stay bound to the mirror without triggering false truncation.
    from scripts.atlas.a1_v9 import compiler

    class _BiliaReaders:
        def sum20_official(self, _lemma: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, lemma: str) -> list[dict[str, Any]]:
            if lemma != "біля":
                return []
            return [
                _mirror(
                    10516,
                    "біля",
                    "біля БІ́ЛЯ, прийм., з род. в. 1. Уживається на позначення місця; коло, близько, недалеко. "
                    "2. Уживається на позначення приблизної кількості; близько. "
                    "Біля сотні людей зібралося на площі (О. Довженко). Джерело: СУМ-20",
                )
            ]

        def vts(self, _lemma: str) -> list[dict[str, Any]]:
            return []

        def analyses(self, _word: str) -> list[dict[str, Any]]:
            return []

    bilia_blk = compiler.dictionary_block(_BiliaReaders(), "біля", "prep", [])
    assert bilia_blk["state"] == "bound" and bilia_blk["source"] == "sum20_mirror_articles"
    assert (
        dic.definition_damaged("Уживається для означення особи або предмета.", source_table="slovnyk_me_entries")
        is None
    )

    # 3. Allowlisted phrase lookup rejects borrowed daytime/evening wording in «доброго ранку», finds verbatim morning & «як справи», waits on unsupported.
    class _PhraseStore:
        def analyses(self, word: str) -> list[dict[str, Any]]:
            return {
                "доброго": [{"lemma": "добрий", "pos": "adj", "tags": "adj:m:v_rod"}],
                "ранку": [{"lemma": "ранок", "pos": "noun", "tags": "noun:inanim:m:v_rod"}],
                "справи": [{"lemma": "справа", "pos": "noun", "tags": "noun:inanim:p:v_naz"}],
            }.get(word, [])

        def sum20_official(self, lemma: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, lemma: str) -> list[dict[str, Any]]:
            if lemma == "ранок":
                return [
                    _mirror(
                        113496,
                        "ранок",
                        "ранок РА́НОК, нку, ч. 1. Початок дня. (7) До́брого ра́нку – традиційне взаємне дружнє вітання при зустрічі вранці. Джерело: СУМ-20",
                    )
                ]
            if lemma == "справа":
                return [
                    _mirror(
                        131626,
                        "справа",
                        "справа СПРА́ВА, и, ж. 1. Робота, заняття. (33) Як спра́ви? – у якому напрямі розвиваються події, як відбувається що-небудь. Джерело: СУМ-20",
                    )
                ]
            return []

        def vts(self, lemma: str) -> list[dict[str, Any]]:
            if lemma == "добрий":
                return [
                    _vts(
                        171861,
                        "добрий до́брий -а, -е. 1》 Доброзичливий. До́брого ра́нку (дня, ве́чора) — вітання вранці (удень, увечері). Джерело: ВТС",
                    )
                ]
            return []

    ps = _PhraseStore()
    morning = dic.lookup_phrase_sense(ps, "доброго ранку")
    assert morning is not None
    assert morning["source"] == "sum20_mirror_articles"
    assert "вранці" in morning["definition"]
    assert "удень" not in morning["definition"] and "увечері" not in morning["definition"]

    how_are_you = dic.lookup_phrase_sense(ps, "як справи")
    assert how_are_you is not None
    assert how_are_you["source"] == "sum20_mirror_articles"
    assert "події" in how_are_you["definition"]

    # When only conflated daytime/evening wording exists, it is rejected so the card waits instead of publishing borrowed text.
    class _ConflatedOnlyStore(_PhraseStore):
        def sum20_mirror(self, lemma: str) -> list[dict[str, Any]]:
            return []

    assert dic.lookup_phrase_sense(_ConflatedOnlyStore(), "доброго ранку") is None
    assert dic.lookup_phrase_sense(ps, "невідомий вислів") is None


def test_f1_shared_pair_classification_and_aspect_heads_variants():
    """Defect class (F1): paired-header shared senses falsely rejected, qualified/variant paired headers missed by aspect_heads, or imperf-only senses admitted."""
    vesum = {
        "придбавати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "придбати": [{"pos": "verb", "tags": "verb:perf:inf"}],
        "з'являтися": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "передавати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "виявляти": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "прощати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
        "писати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
    }

    def fake_analyses(word: str) -> list[dict[str, str]]:
        return vesum.get(word, [])

    # Paired header naming both partners yields 'shared_pair' for shared imperfective-worded leads
    # (apostrophe reflexive infinitive and coordinated infinitives), while genuine perfective wording
    # still ranks as 'perfective' and 'тільки недок.' stays 'imperfective_only'.
    for defn in (
        "З'являтися де-небудь, пересуваючись у повітрі.",
        "Виявляти поблажливість, прощати провину.",
    ):
        assert (
            dic.classify_perfective_sense(
                {"definition": defn, "qualifier": ""},
                analyses=fake_analyses,
                is_combined_article=True,
                pair_names_both=True,
            )
            == "shared_pair"
        ), defn
    assert (
        dic.classify_perfective_sense(
            {"definition": "Придбати за гроші.", "qualifier": ""},
            analyses=fake_analyses,
            is_combined_article=True,
            pair_names_both=True,
        )
        == "perfective"
    )
    assert (
        dic.classify_perfective_sense(
            {"definition": "Придбавати за гроші.", "qualifier": "тільки недок."},
            analyses=fake_analyses,
            is_combined_article=True,
            pair_names_both=True,
        )
        == "imperfective_only"
    )
    # «Док. до писа́ти.» (imperfective-only article) stays 'imperfective', never 'shared_pair'.
    assert (
        dic.classify_perfective_sense(
            {"definition": "Док. до писа́ти.", "qualifier": ""},
            analyses=fake_analyses,
            is_combined_article=True,
            pair_names_both=True,
        )
        == "imperfective"
    )

    # Qualified and multi-variant VTS paired headers plus VTS Roman headers must expose both partners.
    zahub = _vts(
        183907,
        "загублювати загу́блювати -юю, -юєш, недок., розм., рідко, загубити, -гублю, -губиш; мн. загублять; док., перех. "
        "1》 Через неуважність втрачати що-небудь. Джерело: ВТС",
    )
    zustr = _vts(
        4682,
        "зустрічатися зустріча́тися і діал. зострічатися, -аюся, -аєшся, недок., зустрінутися і діал. зострінутися, "
        "зустрітися і діал. зострітися, -інуся, -інешся, док. 1》 Зближатися. Джерело: ВТС",
    )
    prob = _vts(
        103723,
        "пробачати пробача́ти I -аю, -аєш, недок., пробачити, -чу, -чиш, док. Виявляючи поблажливість. "
        "II -аю, -аєш, недок., діал. Пророкувати. Джерело: ВТС",
    )
    for src, target, expected_imperf in (
        (zahub, "загубити", "загублювати"),
        (zustr, "зустрітися", "зустрічатися"),
        (prob, "пробачити", "пробачати"),
    ):
        part = dic.partitions(src, src["headword"])[0]
        (hs, he), _ = dic.split_senses(src, part["span"])
        a_heads = dic.aspect_heads(src, (hs, he), default_head=part.get("head") or src["headword"])
        partner = dic.shared_aspect_partner(a_heads, target)
        assert partner is not None and partner["head"] == expected_imperf, (target, a_heads)


def test_f2_incomplete_fallback_preposition_refused_while_complete_fallback_binds():
    """Defect class (F2): incomplete VTS fallback preposition (в/у lone а) without б) / missing locative) passes undamaged, or complete fallback (на) is falsely rejected."""
    from scripts.atlas.a1_v9 import compiler

    v_mirror = _mirror(
        10936,
        "в",
        "в В¹, невідм., с. Третя літера. В² (У), прийм. Просторові відношення "
        "1. із знах. і місц. в. Уживається на позначення предмета, місця, простору. "
        "2. із знах. і місц. в. Уживається на позначення напряму. Джерело: СУМ-20",
    )
    v_vts_incomplete = _vts(
        558,
        "в I невідм., с. Третя літера. II (у), прийм. Просторові відношення: "
        "1》 із знах. і місц. в. Уживається на означення предмета, місця, простору: "
        "а) всередину якого, куди спрямована дія (знах. в.). "
        "2》 із знах. і місц. в. Уживається на означення напряму. Джерело: ВТС",
    )
    u_mirror = _mirror(
        143528,
        "у",
        "у У¹, невідм., с. Двадцять четверта літера. У² (В), рідко УВ, УВІ́ див. в². У³, виг. Виражає почуття. Джерело: СУМ-20",
    )
    u_vts = _vts(
        11912,
        "у I невідм., с. Двадцять четверта літера. II (в), рідко ув, уві див. в II. III у-у, виг. Виражає почуття. Джерело: ВТС",
    )
    na_mirror = _mirror(
        57403,
        "на",
        "на НА¹, прийм. Просторові відношення 1. із знах. і місц. в. Уживається при позначенні предмета; "
        "// із знах. в. Уживається при позначенні предмета, який служить опорою. Джерело: СУМ-20",
    )
    na_vts_complete = _vts(
        6938,
        "на I прийм. Просторові відношення: 1》 із знах. і місц. в. Уживається для позначення предмета: "
        "а) на якого з метою розміщення спрямовується дія (знах. в.); "
        "б) на якому розташовується, міститься хто-, що-небудь (місц. в.). Джерело: ВТС",
    )

    class _PrepReaders:
        def sum20_official(self, _lemma: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, lemma: str) -> list[dict[str, Any]]:
            return {"в": [v_mirror], "у": [u_mirror], "на": [na_mirror]}.get(lemma, [])

        def vts(self, lemma: str) -> list[dict[str, Any]]:
            return {"в": [v_vts_incomplete], "у": [u_vts], "на": [na_vts_complete]}.get(lemma, [])

        def analyses(self, _word: str) -> list[dict[str, Any]]:
            return []

    readers = _PrepReaders()
    # Direct incomplete VTS check: lone а) clause and missing locative on multi-case sense refused.
    assert (
        dic.definition_damaged(
            "Уживається на означення предмета, місця, простору: а) всередину якого, куди спрямована дія (знах. в.).",
            source_table="slovnyk_me_entries",
            is_preposition=True,
            gov_cases={"знах", "місц"},
        )
        == "incomplete_preposition_definition"
    )
    assert (
        dic.definition_damaged(
            "Уживається для позначення предмета: 1) на якого спрямовується дія (знах. в.).",
            source_table="slovnyk_me_entries",
            is_preposition=True,
            gov_cases={"знах", "місц"},
        )
        == "incomplete_preposition_definition"
    )
    # Both в and its redirect у must stay waiting (dictionary_definition_damaged), never bind incomplete VTS 558.
    v_block = compiler.dictionary_block(readers, "в", "prep", [])
    u_block = compiler.dictionary_block(readers, "у", "prep", [])
    assert v_block["state"] == "unresolved:dictionary_definition_damaged"
    assert u_block["state"] == "unresolved:dictionary_definition_damaged"
    # Complete VTS fallback (на with both а) знах. в. and б) місц. в.) binds cleanly.
    na_block = compiler.dictionary_block(readers, "на", "prep", [])
    assert na_block["state"] == "bound"
    assert na_block["source"] == "slovnyk_me_entries"
    assert na_block["id"] == 6938


def test_bracket_aware_definition_split_and_shown_only_completeness():
    """Defect class: punctuation inside open brackets (e.g. «діал. –») cuts a definition leaving an unclosed bracket, unclosed brackets pass undamaged on any POS, or hidden tail / separate-gov subsenses mask an incomplete shown preposition sense."""
    from scripts.atlas.a1_v9 import compiler

    # 1. VTS `на` sense 2 has «діал. –» inside parentheses before «(місц. в.).»:
    # bracket-aware `_end_of_definition` keeps the full definition intact so both cases and all brackets remain closed.
    na_s2 = _vts(
        6938,
        "на I прийм. Просторові відношення: "
        "1》 із знах. і місц. в. Уживається для позначення предмета: "
        "а) на якого спрямовується дія (знах. в.); б) на якому розташовується предмет (місц. в.). "
        "2》 із знах. і місц. в. Уживається для позначення предмета, місця, простору: "
        "а) у межі яких спрямована дія (знах. в.); "
        'б) у межах яких відбувається дія (уживається паралельно з прийм. "в", діал. – замість прийм.; в) (місц. в.). '
        "|| із знах. в. Уживається для позначення місця, простору, що є кінцевим пунктом руху. Джерело: ВТС",
    )
    na_part = dic.partitions(na_s2, "на")[0]
    parsed_s2 = next(s for s in dic.senses(na_s2, na_part)["senses"] if s["sense_id"] == "s2")
    assert not dic.has_unclosed_bracket(parsed_s2["definition"])
    assert "(місц. в.)" in parsed_s2["definition"]
    assert parsed_s2["definition"].endswith("(місц. в.).")

    # 2. Any POS whose shown definition leaves an opening bracket unclosed is flagged `unclosed_bracket`.
    assert (
        dic.definition_damaged(
            "Уживається для позначення предмета (уживається паралельно з прийм. «в», діал.",
            source_table="slovnyk_me_entries",
            is_preposition=True,
        )
        == "unclosed_bracket"
    )
    assert (
        dic.definition_damaged(
            "Приміщення для навчання (перев. середнього",
            source_table="sum20_mirror_articles",
            is_preposition=False,
        )
        == "unclosed_bracket"
    )

    # 3. Shown-only completeness: an incomplete multi-case preposition definition must be rejected even if the missing
    # case appears in hidden `sense_tail` or in a later subsense with its own government; inheriting subsenses (`gov=[]`) stay valid.
    assert (
        dic.definition_damaged(
            "Уживається для позначення предмета: а) куди спрямована дія (знах. в.); б) де відбувається дія.",
            source_table="slovnyk_me_entries",
            is_preposition=True,
            gov_cases={"знах", "місц"},
            sense_tail=" (місц. в.).",
        )
        == "incomplete_preposition_definition"
    )

    class _EmptyReaders:
        def analyses(self, _word: str) -> list[dict[str, Any]]:
            return []

        def vts(self, _lemma: str) -> list[dict[str, Any]]:
            return []

    prep_part = {"pos": "prep", "span": [0, 0]}
    separate_gov_senses = [
        {
            "sense_id": "s2",
            "definition": "Уживається для позначення місця: а) куди спрямована дія (знах. в.); б) де відбувається дія.",
            "government": [{"frame": "із знах. і місц. в.", "reading": "зі знахідним і місцевим відмінками"}],
        },
        {
            "sense_id": "s2.1",
            "definition": "Уживається для позначення сфери: а) куди (знах. в.); б) де (місц. в.).",
            "government": [{"frame": "із знах. і місц. в.", "reading": "зі знахідним і місцевим відмінками"}],
        },
    ]
    assert (
        compiler._senses_damaged(_EmptyReaders(), "на", "slovnyk_me_entries", separate_gov_senses, part=prep_part)
        == "incomplete_preposition_definition"
    )
    inheriting_gov_senses = [
        {
            "sense_id": "s9",
            "definition": "Уживається для означення події, одночасно з якою відбувається дія (знах. в.).",
            "government": [{"frame": "із знах. і оруд. в.", "reading": "зі знахідним і орудним відмінками"}],
        },
        {
            "sense_id": "s9.1",
            "definition": "Уживається для означення маляти, яке народилося після попереднього (оруд. в.).",
            "government": [],
        },
    ]
    assert (
        compiler._senses_damaged(_EmptyReaders(), "під", "slovnyk_me_entries", inheriting_gov_senses, part=prep_part)
        is None
    )


def test_explicit_article_requires_a_single_whole_partition(monkeypatch):
    """An article label must never collapse numbered, mixed, duplicate or unresolved partitions."""
    src = _vts(45, "замок замо́к -мка́, ч. Пристрій для замикання дверей ключем. Джерело: ВТС")
    [part] = dic.partitions(src, "замок")
    assert dic.explicit_partition(src, "замок", "article") == part
    assert dic.explicit_partition(src, "замок", "s1") is None
    assert dic.explicit_partition(src, "замок", "I") is None
    numbered = {**part, "partition": "s1"}
    for parts in ([], [numbered], [part, numbered], [part, part]):
        monkeypatch.setattr(dic, "partitions", lambda *_args, parts=parts: parts)
        assert dic.explicit_partition(src, "замок", "article") is None


def test_mirror_partitions_accept_interleaved_stress_grouped_superscripts():
    """Defect class: mirror articles with stress-distinct superscript groups (маркер) stay unpartitioned, while broken same-stress sequences (косяк) must still refuse."""
    marker = _mirror(
        52568,
        "маркер",
        "маркер МАРКЕ́Р¹, а, ч., спорт. Той, хто прислуговує під час гри на більярді. "
        "МА́РКЕР¹, а, ч. Письмове приладдя з товстим стрижнем. "
        "МАРКЕ́Р², а, ч. Сільськогосподарське знаряддя. "
        "МА́РКЕР², а, ч. Показник, особливість, ознака чого-небудь. Джерело: СУМ-20",
    )
    parts = dic.partitions(marker, "маркер")
    assert [(p["partition"], p["head"]) for p in parts] == [
        ("МАРКЕ́Р¹", "марке́р"),
        ("МА́РКЕР¹", "ма́ркер"),
        ("МАРКЕ́Р²", "марке́р"),
        ("МА́РКЕР²", "ма́ркер"),
    ]
    explicit = dic.explicit_partition(marker, "маркер", "МА́РКЕР¹")
    assert explicit is not None and explicit["head"] == "ма́ркер"
    assert dic.senses(marker, explicit)["senses"][0]["definition"] == "Письмове приладдя з товстим стрижнем."

    # Broken same-stress sequence (missing ³) and duplicate same-stress ¹ must still refuse.
    kosyak = _mirror(
        45123,
        "косяк",
        "косяк КОСЯ́К¹, а́, ч. Одвірок. КОСЯ́К², а́, ч. Зграя. КОСЯ́К⁴, а́, ч. Помилка. Джерело: СУМ-20",
    )
    assert dic.partitions(kosyak, "косяк") == []
    dup = _mirror(
        93805,
        "попелюха",
        "попелюха ПОПЕЛЮ́ХА¹, и, ж. Перше. ПОПЕЛЮ́ХА¹, и, ж. Друге. Джерело: СУМ-20",
    )
    assert dic.partitions(dup, "попелюха") == []


def test_repeated_word_ignores_stressed_prefix_and_header_variant_ignores_abbreviations():
    """Defect class: combining acute splits «що́до» into a false repeated-word hit after «що», or variant lookup confuses gender abbreviation «ж.» with particle «ж»."""
    assert (
        dic.definition_damaged("Те саме, що що́до.", source_table="sum20_mirror_articles", is_preposition=True) is None
    )
    assert (
        dic.definition_damaged("Те саме, що що.", source_table="sum20_mirror_articles", is_preposition=True)
        == "repeated_word"
    )

    zhe = _vts(
        3096,
        "же I (після голосних) ж, част. Уживається для підсилення. "
        "II (після голосних) ж, спол. 1》 Для протиставлення. Джерело: ВТС",
    )
    parts = dic.partitions(zhe, "же")
    assert dic.header_lists_variant(zhe, parts[0], "ж") is True
    assert dic.header_lists_variant(zhe, parts[0], "а") is False

    kosa = _mirror(1, "коса", "коса КОСА́¹, и́, ж. Знаряддя для косіння. Джерело: СУМ-20")
    kosa_part = dic.partitions(kosa, "коса")[0]
    assert dic.header_lists_variant(kosa, kosa_part, "ж") is False
