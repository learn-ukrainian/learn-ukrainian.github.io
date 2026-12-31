from scripts.a1_course import course


def test_each_point_of_the_standard_is_in_a_lesson_or_excused() -> None:
    """Defect class: a point is lost or reworded, or names a lesson that the outline does not have."""
    tables = course.tables()
    assert tables.check_points(tables.table("standard-points.tsv"), tables.table("lessons.tsv")) == []


def test_planted_errors_in_the_points_are_caught() -> None:
    """Defect class: the check goes blind to a missing point, lesson 115, a changed word, a double or an empty row."""
    tables = course.tables()
    assert tables.self_test_points(tables.table("standard-points.tsv"), tables.table("lessons.tsv")) == 0
