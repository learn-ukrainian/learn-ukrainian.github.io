"""Rendered practice and sound controls in an A1 lesson without Astro islands."""

from pathlib import Path

import pytest

from scripts.a1_course import exercises, newsounds, sound, text, ukrainian
from scripts.a1_course.page import Page, read_page


def lesson(tmp_path: Path, html: str) -> Page:
    built = tmp_path / "index.html"
    built.write_text(f'<div class="learning"><main data-a1-lesson="2"><article>{html}</article></main></div>')
    return read_page(built, 2, edition="1.0")


def test_a_word_button_labels_its_sound_but_a_direction_still_needs_english(tmp_path: Path) -> None:
    def check(label: str) -> list:
        return text.text_faults(lesson(tmp_path, f'<button class="sound word" aria-label="{label}">'
                                        '<span lang="uk">Ма́ма</span></button>'), 1)

    assert not check("Ма́ма")
    assert check("Чита́йте.")


def test_separate_print_and_gloss_fields_do_not_mask_a_mixed_alphabet_word(tmp_path: Path) -> None:
    def check(word: str) -> list:
        return text.text_faults(lesson(tmp_path, f'<div><small>Print</small><b lang="uk">{word}</b></div>'
                                        '<button class="sound review-word"><span lang="uk">я</span><small>I</small></button>'), 1)

    assert not check("А а")
    assert check("мaма")  # Latin a inside the Ukrainian sample


def test_separate_heading_examples_are_not_divided_syllables(tmp_path: Path) -> None:
    def words(body: str) -> set[str]:
        return set(ukrainian.page_words(lesson(tmp_path, body)))

    assert words('<h3><span lang="uk">Ма · Та</span></h3>') == {"Ма", "Та"}
    assert words('<p lang="uk">ма·ма</p>') == {"мама"}


QUESTION = ('<fieldset class="question"><legend>1.</legend><div class="options">'
            '<button class="choice">А</button><button class="choice">М</button></div></fieldset>')


def test_native_questions_require_real_unanswered_choices(tmp_path: Path) -> None:
    def faults(body: str) -> list:
        return exercises.exercise_faults(lesson(tmp_path, body), 1, {})

    assert not faults(QUESTION)
    assert faults(QUESTION.replace('<button class="choice">М</button>', ''))
    assert faults(QUESTION.replace(">М<", ">А<"))
    assert faults(QUESTION.replace('class="choice"', 'class="choice" data-result="right"'))
    assert faults('<p>Choose.</p>')


def is_activity(page: Page, prompt: str) -> bool:
    return next(line.activity for line in page.lines if line.text == prompt)


def test_a_prompt_belongs_to_the_activity_it_introduces_only(tmp_path: Path) -> None:
    prompt = '<p>Choose a letter.</p>'
    assert is_activity(lesson(tmp_path, prompt + QUESTION), "Choose a letter.")
    assert not is_activity(lesson(tmp_path, QUESTION + '<section>' + prompt + '</section>'), "Choose a letter.")


@pytest.mark.parametrize(("good", "bad"), [
    ('<button class="sound listen" aria-label="Preview а"></button>', '<p>Preview of this draft</p>'),
    ('<p>Tap any letter for a preview.</p><div class="alphabet"><button>А а</button></div>', '<p>Preview only</p>'),
    ('<p>Allow about 40–45 minutes.</p>', '<p>Editing time 45 minutes.</p>'),
])
def test_control_labels_and_context_leave_real_production_notes_visible(
    tmp_path: Path, good: str, bad: str
) -> None:
    assert not text.text_faults(lesson(tmp_path, good), 1)
    assert text.text_faults(lesson(tmp_path, good + bad), 1)


def test_computer_voice_credit_needs_both_the_source_and_the_speaker(tmp_path: Path) -> None:
    def credit(name: str) -> bool:
        page = lesson(tmp_path, f'<footer><p>Computer voices {name} from <a href="{sound.GEMINI}">Google Gemini</a></p></footer>')
        return sound._credited(page, sound.GEMINI, "computer-Leda")

    assert credit("Leda")
    assert not credit("Puck")


def test_a_context_recording_must_contain_the_review_word(tmp_path: Path) -> None:
    addr = "/audio/a1/lesson-03/talk.mp3"

    def check(word: str) -> dict[str, str]:
        page = lesson(tmp_path, f'<button class="sound face" data-say="{addr}" aria-label="Play Ма́ма тут."></button>'
                      f'<button class="sound review-word" data-say="{addr}"><span lang="uk">{word}</span><small>here</small></button>')
        return sound.recordings(page)

    assert check("тут") == {addr: "Play Ма́ма тут."}
    assert sound.TWO in check("там")[addr]


def test_letter_forms_stand_for_one_sound_only_if_the_pair_matches(tmp_path: Path) -> None:
    def labels(pair: str) -> str:
        page = lesson(tmp_path, f'<span class="pairs"><button class="sound word" data-say="/a.mp3">'
                      f'<span lang="uk">{pair}</span></button></span><button data-say="/a.mp3">а</button>')
        return sound.recordings(page)["/a.mp3"]

    assert sound.TWO not in labels("А а")
    assert sound.TWO in labels("А і")


def test_a_native_lesson_uses_only_the_actual_recording_owner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A same-named local file must neither supply a borrowed credit nor hide a joined take."""
    address = "/audio/a1/lesson-03/line.mp3"
    page = lesson(tmp_path, f'<button data-say="{address}">Ма́ма тут.</button>')
    local = {"unused": {"joined": "yes"}, "line": {"source": sound.GEMINI}}
    owner = tmp_path / "lesson-03/lesson.ts"
    owner.parent.mkdir()
    owner.touch()
    monkeypatch.setattr(sound, "sources", lambda page, path, site: {"line": {"source": sound.ANNA, "joined": "yes"}})
    result = newsounds.practice_sources(page, local, tmp_path, tmp_path, tmp_path)
    assert result == {"line": {"source": sound.ANNA, "joined": "yes"}}
    owner.unlink()
    assert "line" not in newsounds.practice_sources(page, local, tmp_path, tmp_path, tmp_path)


def test_a_new_take_needs_a_unique_voice_row_with_a_real_source(tmp_path: Path) -> None:
    folder = tmp_path / "lesson-02"
    folder.mkdir()
    page = lesson(tmp_path, '<button data-say="/audio/a1/lesson-02/new.mp3">Ма́ма тут.</button>')

    def check(source: str, count: int = 1) -> dict:
        row = f"new\tМа́ма тут.\tcomputer-Leda\t{source}\n"
        (folder / "voices.tsv").write_text("file\ttext\tspeaker\toriginal\n" + row * count)
        return newsounds.practice_sources(page, {}, tmp_path, tmp_path, tmp_path)

    assert check(sound.GEMINI)["new"] == {"source": sound.GEMINI, "uk": "Ма́ма тут.", "voice": "computer-Leda"}
    assert not check("")
    assert not check(sound.GEMINI, 2)


def test_a_model_conversation_counts_the_spoken_lines_once_without_the_speaker(tmp_path: Path) -> None:
    page = lesson(tmp_path, '<div id="main-text"><div class="dialogue"><div class="turn">'
                  '<button class="sound face" aria-label="Play Ма́ма тут."></button>'
                  '<div><button class="sound who">Ма́рта</button><span class="line">Ма́ма тут.</span></div>'
                  '</div></div></div>')
    assert page.passage == ["Ма́ма тут."]
    page.edition = "2.0"
    assert any("2 Ukrainian words" in fault.reason for fault in text.unit_faults(page, 1))


@pytest.mark.parametrize("body", [
    '<button class="choice"><svg role="img" aria-label="Cat"></svg></button>'
    '<button class="choice"><svg role="img" aria-label="Whale"></svg></button>',
    '<span lang="uk">м<button class="choice">а</button>м<button class="choice">а</button></span>',
    '<div class="contact-list"><button lang="uk">Ма́ма</button><button lang="uk">Та́то</button></div><output></output>',
])
def test_native_choice_identity_includes_picture_and_position(tmp_path: Path, body: str) -> None:
    kind = "builder" if "output" in body else "stress" if "span" in body else "animals"

    def check(content: str) -> list:
        page = lesson(tmp_path, f'<fieldset class="question {kind}">{content}</fieldset>')
        return exercises.exercise_faults(page, 1, {})

    assert not check(body)
    assert check(body.replace("Whale", "Cat").replace("<output></output>", "").replace('м<button class="choice">а</button>', '', 1))


def test_a_position_label_must_match_the_printed_vowel(tmp_path: Path) -> None:
    def check(label: str) -> list:
        page = lesson(tmp_path, f'<fieldset class="question stress"><button class="choice" aria-label="{label}">и</button></fieldset>')
        return text.text_faults(page, 1)

    assert not check("и · 2")
    assert check("е · 2")


def test_a_syllabified_button_still_has_to_spell_the_recorded_word(tmp_path: Path) -> None:
    def check(divided: str) -> str:
        page = lesson(tmp_path, f'<button class="sound word" data-say="/a.mp3">{divided}</button>'
                      '<button class="sound word" data-say="/a.mp3">Ма́ма</button>')
        page.transcripts["/a.mp3"] = "Ма́ма"
        return sound.recordings(page)["/a.mp3"]

    assert sound.TWO not in check("Ма́-ма")
    assert sound.TWO in check("Ма́-та")


def test_a_borrowed_word_needs_the_reason_from_its_own_cast(tmp_path: Path) -> None:
    address = "/audio/a1/lesson-03/line.mp3"
    page = lesson(tmp_path, f'<button data-say="{address}">Ма́ма</button>')
    about = {"line": {"source": sound.GEMINI, "voice": "computer-Leda", "uk": "Ма́ма"}}
    voices = tmp_path / "lesson-02/voices.tsv"
    owner = tmp_path / "lesson-03/voices.tsv"
    for path in (voices, owner):
        path.parent.mkdir()
        path.write_text("file\ttext\tspeaker\toriginal\nline\tМа́ма\tcomputer-Leda\tnone exists\n")
    assert newsounds.practice_reasons(page, about, voices) == {"line"}
    owner.write_text(voices.read_text().replace("computer-Leda", "computer-Puck"))
    assert not newsounds.practice_reasons(page, about, voices)


def test_an_inline_task_does_not_hide_unrelated_orders_or_a_production_note(tmp_path: Path) -> None:
    listen = '<button class="sound listen" data-say="/a.mp3">Play</button>'
    assert lesson(tmp_path, f'<p>Tap the sound. {listen}</p>').lines[0].activity
    assert not lesson(tmp_path, '<div class="cue"><p>Choose your answer.</p></div>').lines[0].activity
    assert text.text_faults(lesson(tmp_path, '<p>Tap TODO for a preview.</p>' + QUESTION), 1)


def test_a_recording_of_a_sentence_cannot_replace_an_individual_word(tmp_path: Path) -> None:
    def check(kind: str) -> str:
        page = lesson(tmp_path, '<button class="sound face" data-say="/a.mp3" aria-label="Play Ма́ма тут."></button>'
                      f'<button class="sound {kind}" data-say="/a.mp3">тут</button>')
        return sound.recordings(page)["/a.mp3"]

    assert sound.TWO not in check("review-word")
    assert sound.TWO in check("word")


def test_a_playback_label_must_include_all_the_printed_ukrainian(tmp_path: Path) -> None:
    def check(extra: str) -> str:
        page = lesson(tmp_path, '<button class="sound word" data-say="/a.mp3"><span lang="uk">Ма́ма</span>'
                      f'{extra}</button><button data-say="/a.mp3">Ма́ма</button>')
        return sound.recordings(page)["/a.mp3"]

    assert sound.TWO not in check('<small>mum</small>')
    assert sound.TWO in check('<span lang="uk">тут</span>')


def test_words_sharing_a_phrase_take_must_spell_the_phrase_in_order(tmp_path: Path) -> None:
    def check(second: str, first: str = "Ма́ма") -> str:
        page = lesson(tmp_path, f'<span class="phrase"><button class="sound word" data-say="/a.mp3">{first}</button>'
                      f'<button class="sound word" data-say="/a.mp3">{second}</button></span>')
        page.transcripts["/a.mp3"] = "Ма́ма тут."
        return sound.recordings(page)["/a.mp3"]

    assert check("тут") == "Ма́ма тут."
    assert sound.TWO in check("там")
    assert sound.TWO in check("тут тут")
    assert sound.TWO in check("Ма́ма", "тут")


def test_a_translation_is_not_an_order_but_nearby_prose_still_counts(tmp_path: Path) -> None:
    gloss = ('<ul class="cards"><li><button class="sound review-word"><span lang="uk">Слу́хайте.</span>'
             '<small>Listen.</small></button></li></ul>')
    translation, prose = lesson(tmp_path, gloss + '<p>Listen.</p>').lines
    assert translation.activity and not prose.activity


def test_an_attempt_can_follow_a_list_of_steps_but_not_across_a_heading(tmp_path: Path) -> None:
    steps = '<ol><li>Say hello.</li><li>Say goodbye.</li></ol>'
    attempt = '<div class="attempt"><button class="action">Show model</button></div>'
    assert all(line.activity for line in lesson(tmp_path, steps + attempt).lines[:2])
    assert not lesson(tmp_path, steps + '<h2>Next</h2>' + attempt).lines[0].activity


def test_a_review_gloss_is_not_part_of_the_recording(tmp_path: Path) -> None:
    def check(word: str) -> str:
        page = lesson(tmp_path, f'<button class="sound review-word" data-say="/a.mp3"><span lang="uk">{word}</span>'
                      '<small>alphabet (also алфаві́т)</small></button><button data-say="/a.mp3">алфа́віт</button>')
        return sound.recordings(page)["/a.mp3"]

    assert sound.TWO not in check("алфа́віт")
    assert sound.TWO in check("сло́во")


def test_a_numbered_vowel_button_must_label_the_vowel_it_prints(tmp_path: Path) -> None:
    def check(label: str) -> list:
        page = lesson(tmp_path, f'<p lang="uk"><mark>К<button class="choice" aria-label="{label}">і</button>н</mark></p>')
        return text.text_faults(page, 1)

    assert not check("і, 1")
    assert check("о, 1")


def test_a_writing_prompt_introduces_the_actual_card(tmp_path: Path) -> None:
    prompt = '<p>Write your name.</p>'
    card = '<div class="blank-card"><span>Name</span></div>'
    assert lesson(tmp_path, prompt + card).lines[0].activity
    assert not lesson(tmp_path, prompt + '<h3>Next</h3>' + card).lines[0].activity


def test_a_question_heading_can_introduce_a_prompt_and_choices(tmp_path: Path) -> None:
    heading = '<h3>Choose a vowel</h3><p>Which vowel is stressed?</p>'
    assert is_activity(lesson(tmp_path, heading + QUESTION), "Choose a vowel")
    assert not is_activity(lesson(tmp_path, heading + '<h3>Next</h3>' + QUESTION), "Choose a vowel")


def test_sibling_questions_need_consecutive_numbers_in_each_set(tmp_path: Path) -> None:
    def check(number: int) -> list:
        group = "<div>" + QUESTION + QUESTION.replace("1.", f"{number}.") + "</div>"
        return exercises.exercise_faults(lesson(tmp_path, group + group), 1, {})

    assert not check(2)
    assert check(3)
    assert check(1)


def test_a_numbered_set_can_continue_across_layout_wrappers(tmp_path: Path) -> None:
    def check(number: int) -> list:
        group = "<div>" + QUESTION + "</div><div>" + QUESTION.replace("1.", f"{number}.") + "</div>"
        return exercises.exercise_faults(lesson(tmp_path, group), 1, {})

    assert not check(2)
    assert check(4)


@pytest.mark.parametrize(("good", "bad"), [
    ('<div class="sign-line"><svg class="picture"></svg><div>Open —</div></div>', '<div>Open the book.</div>'),
    ('<p>Notice these pairs.</p><ul class="neighbours"><li>А Б</li></ul>', '<p>Notice these pairs.</p><ul></ul>'),
    ('<p>Watch the pen.</p><p>First line.</p><p>Second line.</p><div class="pen"><svg></svg></div>',
     '<p>Watch the pen.</p><h2>Next</h2><div class="pen"><svg></svg></div>'),
    ('<table><tr><td></td><td>Listen for</td></tr><tr><td>А</td><td>а</td></tr></table>',
     '<table><tr><td></td><td>Listen for a bell.</td></tr></table>'),
])
def test_an_attached_prompt_or_caption_needs_its_displayed_example(tmp_path: Path, good: str, bad: str) -> None:
    assert lesson(tmp_path, good).lines[0].activity
    assert not lesson(tmp_path, bad).lines[0].activity


def test_a_divided_word_is_heard_only_when_its_button_has_the_right_take(tmp_path: Path) -> None:
    def check(divided: str) -> list:
        page = lesson(tmp_path, f'<p><button class="sound word" data-say="/a.mp3">{divided}</button>'
                      '<button class="sound word" data-say="/a.mp3">Ма́ма</button></p>')
        page.transcripts["/a.mp3"] = "Ма́ма"
        return [f for f in sound.sound_faults(page, tmp_path, {}, {}, [])
                if "has no recording" in f.reason or "one recording for different words" in f.reason]

    assert not check("Ма́-ма")
    assert check("Ма́-та")


def test_a_separate_cast_reason_needs_a_matching_registered_take(tmp_path: Path) -> None:
    folder = tmp_path / "lesson-02"
    folder.mkdir()
    (folder / "voices.tsv").write_text(
        "file\ttext\tspeaker\treason\toriginal\nnew\tМа́ма\tcomputer-Leda\t None Exists \tNo suitable human take.\n"
    )
    address = "audio/a1/lesson-02/new.mp3"
    page = lesson(tmp_path, f'<button data-say="/{address}">Ма́ма</button>')

    def check(voice: str) -> set[str]:
        take = {"file": address, "voice": voice, "model": "gemini-tts", "way": "list"}
        (folder / "recordings.tsv").write_bytes(newsounds.recordings.register_bytes([take]))
        about = newsounds.practice_sources(page, {}, tmp_path, tmp_path, tmp_path)
        return newsounds.practice_reasons(page, about, folder / "voices.tsv")

    assert check("Leda") == {"new"}
    assert not check("Puck")


def test_dialogue_uses_the_whole_line_and_checks_the_same_speaker_across_continuations(tmp_path: Path) -> None:
    from scripts.a1_course import conversation

    body = ('<h2>At home</h2><div class="dialogue"><button class="conversation" data-say="/whole.mp3"></button>'
            '<div class="turn"><button class="sound face" data-say="/first.mp3"></button>'
            '<button class="sound who"><span lang="uk">Ні́на</span> · Nina</button>'
            '<span class="line"><span class="phrase"><button data-say="/word.mp3">Ма́ма</button> тут.</span>'
            '<small>Mum is here.</small></span></div>'
            '<div class="turn"><button class="sound face" data-say="/second.mp3"></button>'
            '<span class="line">Та́то там.</span></div></div>')
    page = lesson(tmp_path, body)
    whole: dict[str, list[sound.Turn]] = {}
    talks = list(sound.conversations(page, by_playback=True, whole_files=whole))
    assert talks and talks[0][1] == whole["/whole.mp3"]
    assert [(t.speaker, t.text, t.addresses) for t in talks[0][1]] == [
        ("Nina", "Ма́ма тут.", ("/first.mp3",)), ("Nina", "Та́то там.", ("/second.mp3",))
    ]
    about = {"first": {"uk": "Ма́ма тут.", "voice": "anna"}, "second": {"uk": "Та́то там.", "voice": "anna"}}
    assert not conversation.all_faults(page, about, tmp_path)
    about["second"]["voice"] = "halia"
    assert any(rule == "voice" for rule, _, _ in conversation.all_faults(page, about, tmp_path))
    silent = lesson(tmp_path, body.replace('data-say="/first.mp3"', 'disabled'))
    assert any(rule == "silent" for rule, _, _ in conversation.all_faults(silent, about, tmp_path))


def test_a_later_illustration_cannot_turn_unrelated_prose_into_an_exercise(tmp_path: Path) -> None:
    prefix = '<p>Choose your answer.</p><p>Here is a short prompt.</p>'
    assert is_activity(lesson(tmp_path, prefix + QUESTION), "Choose your answer.")
    story = prefix + '<p>A story.</p><p>More prose.</p><svg class="picture"></svg>'
    assert not is_activity(lesson(tmp_path, story), "Choose your answer.")


def test_a_role_play_can_follow_its_steps_but_an_unrelated_picture_cannot(tmp_path: Path) -> None:
    intro = '<p>Try the conversation.</p><p>First listen.</p><ol><li>Say hello.</li></ol>'
    role = '<div class="speaking"><div class="speak-pause"><button class="sound face"></button></div></div>'
    assert all(line.activity for line in lesson(tmp_path, intro + role).lines[:3])
    assert not lesson(tmp_path, intro + '<svg class="picture"></svg>').lines[0].activity


def test_a_dictation_prompt_can_introduce_a_play_all_control(tmp_path: Path) -> None:
    intro = '<p>Write every line.</p><p>You will hear each twice.</p>'

    play_all = lesson(tmp_path, intro + '<button class="sound action">Play all</button>')
    word = lesson(tmp_path, intro + '<button class="sound word">Ма́ма</button>')
    assert is_activity(play_all, "Write every line.")
    assert not is_activity(word, "Write every line.")


def test_practice_directions_do_not_trigger_a_prose_warning(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    prompt = '<p>Listen. Choose a letter. Tap it.</p>'
    assert not text.text_faults(lesson(tmp_path, prompt + QUESTION), 1)
    assert not capsys.readouterr().out
    assert not text.text_faults(lesson(tmp_path, prompt), 1)
    assert "warning" in capsys.readouterr().out


def test_a_recall_question_is_not_a_command_to_memorise(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert not text.text_faults(lesson(tmp_path, '<p>Remember the pairs? Write every word. Read them aloud.</p>'), 1)
    assert not capsys.readouterr().out
    assert not text.text_faults(lesson(tmp_path, '<p>Remember the pairs. Write every word. Read them aloud.</p>'), 1)
    assert "warning" in capsys.readouterr().out
