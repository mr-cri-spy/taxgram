import pytest

from review_manifest import source_manifest, validate_binding


def doc(digest, role="input"):
    return {"digest": digest, "role": role}


def test_review_bound_to_exact_source_set():
    docs = [doc("b" * 64), doc("a" * 64)]
    review = {"reviewer": "synthetic reviewer", "source_manifest": source_manifest(docs)}
    validate_binding(review, docs)
    validate_binding(review, list(reversed(docs)))
    with pytest.raises(ValueError, match="stale"):
        validate_binding(review, [doc("c" * 64), docs[0]])
    with pytest.raises(ValueError, match="stale"):
        validate_binding(review, docs[:1])


@pytest.mark.parametrize("docs", [
    [], [doc("a" * 64, "reference")], [doc("invalid")],
    [doc("a" * 64), doc("a" * 64)],
])
def test_invalid_manifests_are_rejected(docs):
    with pytest.raises(ValueError):
        source_manifest(docs)


@pytest.mark.parametrize("reviewer", [None, "", "  ", 1])
def test_missing_reviewer_is_rejected(reviewer):
    docs = [doc("a" * 64)]
    with pytest.raises(ValueError, match="reviewer"):
        validate_binding({"reviewer": reviewer, "source_manifest": source_manifest(docs)}, docs)
