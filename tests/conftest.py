import pytest


@pytest.fixture
def limitless():
    from hercpycsv.structures import TextFeatures

    return TextFeatures(is_free_text=True)


@pytest.fixture
def limited():
    from hercpycsv.structures import TextFeatures

    return TextFeatures(is_free_text=True, max_expected_len=40)
