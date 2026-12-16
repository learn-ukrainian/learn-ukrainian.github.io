"""The word store's two record shapes: lexical (lemma, pos, forms) and `kind: formula` (text, parts)."""

from scripts.curriculum.evidence.word_records import form_for_tag, is_formula, lexical, printed

WORD = {"id": "W-001", "lemma": "день", "pos": "noun", "forms": []}
FORMULA = {"id": "W-002", "kind": "formula", "text": "Добрий день!", "parts": [{"word": "W-001", "form": "день"}]}


def test_accessors_read_both_record_shapes():
    assert [is_formula(WORD), is_formula(FORMULA)] == [False, True]
    assert lexical([WORD, FORMULA, "not a record"]) == [WORD]
    assert printed(WORD) == "день"
    assert printed(FORMULA) == "Добрий день!"
    assert printed({"id": "W-003"}) is None


def test_form_for_tag_prefers_learner_form_over_non_learner():
    """Defect class: a non-learner or excluded-marker form overrides a learner form sharing the same tag."""
    record = {
        "id": "W-001",
        "lemma": "слово",
        "forms": [
            {"form": "слово", "tags": "noun:inanim:n:v_naz", "learner": True, "markers": []},
            {"form": "слово_arch", "tags": "noun:inanim:n:v_naz", "learner": False, "markers": [{"marker": "arch"}]},
            {"form": "слово_marked", "tags": "noun:inanim:n:v_naz", "learner": True, "markers": ["subst"]},
            {"form": "старе", "tags": "noun:inanim:n:v_rod:arch", "learner": False, "markers": [{"marker": "arch"}]},
        ],
    }
    assert form_for_tag(record, "noun:inanim:n:v_naz")["form"] == "слово"
    # When only non-learner forms exist for a tag, the entry stays available.
    assert form_for_tag(record, "noun:inanim:n:v_rod:arch")["form"] == "старе"
    assert form_for_tag(FORMULA, "noun:inanim:m:v_naz") is None
    assert form_for_tag(record, "missing:tag") is None


def test_form_for_tag_drops_third_person_post_preposition_form_when_plain_exists():
    """Defect class: post-preposition 3rd-person pronoun forms win over plain forms under the same tag."""
    vin = {
        "id": "W-003",
        "lemma": "він",
        "forms": [
            {"form": "його", "tags": "noun:unanim:m:v_zna:pron:pers:3", "learner": True, "markers": []},
            {"form": "нього", "tags": "noun:unanim:m:v_zna:pron:pers:3", "learner": True, "markers": []},
            {"form": "ньому", "tags": "noun:unanim:n:v_mis:pron:pers:3", "learner": True, "markers": []},
            {"form": "ньому", "tags": "noun:unanim:m:v_mis:pron:pers:3", "learner": True, "markers": []},
            {"form": "нім", "tags": "noun:unanim:m:v_mis:pron:pers:3", "learner": True, "markers": []},
        ],
    }
    vona_reversed = {
        "id": "W-004",
        "lemma": "вона",
        "forms": [
            {"form": "її", "tags": "noun:unanim:f:v_zna:pron:pers:3", "learner": True, "markers": []},
            {"form": "неї", "tags": "noun:unanim:f:v_zna:pron:pers:3", "learner": True, "markers": []},
            {"form": "ній", "tags": "noun:unanim:f:v_mis:pron:pers:3", "learner": True, "markers": []},
        ],
    }
    vony_reversed = {
        "id": "W-008",
        "lemma": "вони",
        "forms": [
            {"form": "їх", "tags": "noun:unanim:p:v_rod:pron:pers:3", "learner": True, "markers": []},
            {"form": "них", "tags": "noun:unanim:p:v_rod:pron:pers:3", "learner": True, "markers": []},
            {"form": "них", "tags": "noun:unanim:p:v_mis:pron:pers:3", "learner": True, "markers": []},
        ],
    }
    dytyna = {
        "id": "W-202",
        "lemma": "дитина",
        "forms": [
            {"form": "дитини", "tags": "noun:anim:p:v_naz", "learner": True, "markers": []},
            {"form": "діти", "tags": "noun:anim:p:v_naz", "learner": True, "markers": []},
        ],
    }

    assert form_for_tag(vin, "noun:unanim:m:v_zna:pron:pers:3")["form"] == "його"
    assert form_for_tag(vona_reversed, "noun:unanim:f:v_zna:pron:pers:3")["form"] == "її"
    assert form_for_tag(vony_reversed, "noun:unanim:p:v_rod:pron:pers:3")["form"] == "їх"
    # Locatives have no plain form and stay available (preserving last-wins when two remain).
    assert form_for_tag(vin, "noun:unanim:n:v_mis:pron:pers:3")["form"] == "ньому"
    assert form_for_tag(vin, "noun:unanim:m:v_mis:pron:pers:3")["form"] == "нім"
    assert form_for_tag(vona_reversed, "noun:unanim:f:v_mis:pron:pers:3")["form"] == "ній"
    assert form_for_tag(vony_reversed, "noun:unanim:p:v_mis:pron:pers:3")["form"] == "них"
    # Unrelated multi-form tags preserve the present last-wins choice without ranking.
    assert form_for_tag(dytyna, "noun:anim:p:v_naz")["form"] == "діти"
