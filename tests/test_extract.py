from snowsql_aiguide.extract import extract_sections, chunk_sections, ExtractedSection

def test_extract_sections_basic():
    html = """
    <html>
        <head><title>Test Page</title></head>
        <body>
            <h1>Main Title</h1>
            <p>Intro text.</p>
            <h2>Section 1</h2>
            <p>Section 1 text.</p>
            <h3>Subsection 1.1</h3>
            <p>Subsection text.</p>
        </body>
    </html>
    """
    title, sections = extract_sections(html)
    assert title == "Test Page"
    assert len(sections) == 3
    
    assert sections[0].heading == "Main Title"
    assert sections[0].text == "Intro text."
    assert sections[0].breadcrumbs == ["Main Title"]
    
    assert sections[1].heading == "Section 1"
    assert sections[1].text == "Section 1 text."
    assert sections[1].breadcrumbs == ["Main Title", "Section 1"]
    
    assert sections[2].heading == "Subsection 1.1"
    assert sections[2].text == "Subsection text."
    assert sections[2].breadcrumbs == ["Main Title", "Section 1", "Subsection 1.1"]

def test_chunk_sections_split():
    long_text = "word " * 100
    section = ExtractedSection(heading="Head", breadcrumbs=[], text=long_text.strip())
    
    # max_words=40, so 100 words should split into 3 chunks (40, 40, 20)
    # but chunk_sections might merge the last one if it's too small (min_words)
    # let's try max=40, min=10. 100 -> 40, 40, 20. All > 10.
    
    chunks = chunk_sections([section], max_words=40, min_words=10)
    assert len(chunks) == 3
    assert len(chunks[0].text.split()) == 40
    assert len(chunks[1].text.split()) == 40
    assert len(chunks[2].text.split()) == 20

def test_chunk_sections_merge():
    s1 = ExtractedSection(heading="H1", breadcrumbs=[], text="short text")
    s2 = ExtractedSection(heading="H2", breadcrumbs=[], text="another short text")
    
    # min_words=20. s1 is 2 words. s2 is 3 words. 
    # Buffer s1. s2 comes. buffer+s2 = 5 words < 20. Buffer is now s1+s2.
    # End loop. Emit buffer.
    
    chunks = chunk_sections([s1, s2], max_words=100, min_words=20)
    assert len(chunks) == 1
    assert "short text" in chunks[0].text
    assert "another short text" in chunks[0].text
