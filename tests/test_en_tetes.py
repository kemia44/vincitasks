import pytest

EN_TETES_ATTENDUS = {
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}


@pytest.mark.parametrize(
    "methode, url",
    [
        ("get", "/health"),
        ("get", "/tasks"),
        ("get", "/tasks/search?q=test"),
        ("get", "/tasks/999"),
        ("get", "/route-inexistante"),
        ("post", "/tasks"),
    ],
)
def test_en_tetes_de_securite(client, methode, url):
    resp = getattr(client, methode)(url)
    for nom, valeur in EN_TETES_ATTENDUS.items():
        assert resp.headers.get(nom) == valeur, f"{nom} absent ou incorrect sur {url}"
    csp = resp.headers.get("Content-Security-Policy", "")
    assert "default-src 'none'" in csp, f"CSP absente ou trop permissive sur {url}"
