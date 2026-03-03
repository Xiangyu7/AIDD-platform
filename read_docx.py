from docx import Document

doc = Document('schrodinger_guide.docx')
for p in doc.paragraphs:
    print(p.text)
