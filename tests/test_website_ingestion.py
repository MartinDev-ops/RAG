from src.website_ingestion import chunk_web_pages, clean_page_html, WebPage


def test_clean_page_html_removes_navigation_and_footer():
    html = """
    <html><body>
      <header>Logo Menu</header>
      <main><h1>Full-stack AI</h1><p>ZAIO offers an online bootcamp.</p></main>
      <footer>Copyright</footer>
    </body></html>
    """

    text = clean_page_html(html, "https://www.zaio.io/")

    assert "Full-stack AI" in text
    assert "online bootcamp" in text
    assert "Copyright" not in text
    assert "Logo Menu" not in text


def test_website_chunks_keep_url_metadata_and_stable_ids():
    page = WebPage("https://www.zaio.io/courses/", "ZAIO offers a Fullstack AI Engineer programme.")
    first = chunk_web_pages([page], chunk_size=100, overlap=10)
    second = chunk_web_pages([page], chunk_size=100, overlap=10)

    assert first == second
    assert first[0].source == "Website"
    assert first[0].url == "https://www.zaio.io/courses/"
    assert first[0].page is None
