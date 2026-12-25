import pytest

from app.urls import InvalidUrl, clean, loose, normalize, variants


@pytest.mark.parametrize("a,b", [
    ("https://GitHub.com", "https://github.com/"),
    ("https://a.com:443/x", "https://a.com/x"),
    ("http://a.com:80", "http://a.com"),
    ("https://a.com/x/", "https://a.com/x"),
    ("https://a.com/?utm_source=n&id=1", "https://a.com?id=1"),
    ("https://a.com/?fbclid=1&gclid=2", "https://a.com"),
    ("https://a.com/x#section", "https://a.com/x"),
    ("https://a.com/?b=2&a=1", "https://a.com/?a=1&b=2"),
    ("https://a.com/한글?q=가 나".replace(" ", "+"), "https://a.com/%ed%95%9c%EA%B8%80?q=%EA%B0%80+%eb%82%98"),
    ("https://a.com/%7Eme", "https://a.com/~me"),
    ("https://한글.com", "https://xn--bj0bj06e.com"),
])
def test_same(a, b):
    assert normalize(clean(a)) == normalize(clean(b))


@pytest.mark.parametrize("a,b", [
    ("https://a.com/?id=1", "https://a.com/?id=2"),
    ("https://a.com/#/one", "https://a.com/#/two"),
    ("https://a.com/#!one", "https://a.com/#!two"),
    ("https://a.com/a%2Fb", "https://a.com/a/b"),
    ("https://a.com/?a=1&a=2", "https://a.com/?a=2&a=1"),
    ("https://a.com/A", "https://a.com/a"),
    ("http://nas:5000", "http://nas:5001"),
    ("http://a.com", "https://a.com"),
    ("https://www.a.com", "https://a.com"),
])
def test_different(a, b):
    assert normalize(clean(a)) != normalize(clean(b))


@pytest.mark.parametrize("a,b,similar", [
    ("http://a.com/x", "https://a.com/x", True), ("https://www.a.com", "https://a.com", True),
    ("http://www.a.com:80/", "https://a.com:443", True), ("http://nas:5000", "https://nas:5000", True),
    ("http://nas:5000", "http://nas:5001", False), ("https://www2.a.com", "https://a.com", False),
    ("https://a.com/?id=1", "http://a.com/?id=2", False), ("https://a.com/A", "http://a.com/a", False),
])
def test_similar(a, b, similar):
    a, b = normalize(clean(a)), normalize(clean(b))
    assert (loose(a) == loose(b)) == similar == (b in variants(a))
    assert a in variants(a)


@pytest.mark.parametrize("raw,out", [
    ("example.com", "https://example.com"), (" example.com:8080/a ", "https://example.com:8080/a"),
    ("http://192.168.0.2:5000", "http://192.168.0.2:5000"), ("http://[fd00::1]:80/", "http://[fd00::1]:80/"),
])
def test_clean(raw, out):
    assert clean(raw) == out


@pytest.mark.parametrize("raw", [
    "", "javascript:alert(1)", "JAVASCRIPT:alert(1)", "java\nscript:alert(1)", "data:text/html,x", "file:///etc/passwd",
    "ftp://a.com", "https://", "https://a.com:99999", "https://user:pw@a.com", "mailto:a@b.com", "https://a.com\\@b.com",
    "a b.com", "javascript://a.com/%0aalert(1)",
])
def test_rejected(raw):
    with pytest.raises(InvalidUrl):
        clean(raw)
