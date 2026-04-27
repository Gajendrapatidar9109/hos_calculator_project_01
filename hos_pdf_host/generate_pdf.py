#!/usr/bin/env python3
"""
HOS Calculator Project - PDF Documentation Generator
Converts markdown documentation to professional PDF format
"""

import os
import sys

def generate_pdf():
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
    except ImportError:
        print("Installing required packages...")
        os.system("pip install reportlab")
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib import colors

    # Read the markdown documentation
    doc_path = os.path.join(os.path.dirname(__file__), 'PROJECT_DOCUMENTATION.md')
    
    if not os.path.exists(doc_path):
        print(f"Error: {doc_path} not found")
        return False

    with open(doc_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Create PDF
    pdf_path = os.path.join(os.path.dirname(__file__), 'HOS_Calculator_Project_Documentation.pdf')
    
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=0.5*inch,
        leftMargin=0.5*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch,
        title="HOS Calculator & Tracker - Project Documentation"
    )

    # Define styles
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#0066cc'),
        spaceAfter=30,
        alignment=1  # Center
    )

    heading1_style = ParagraphStyle(
        'CustomHeading1',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#003399'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )

    heading2_style = ParagraphStyle(
        'CustomHeading2',
        parent=styles['Heading2'],
        fontSize=13,
        textColor=colors.HexColor('#005588'),
        spaceAfter=10,
        spaceBefore=10,
        fontName='Helvetica-Bold'
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=10,
        spaceAfter=8,
        alignment=4  # Justify
    )

    # Build story
    story = []
    
    # Parse markdown and create elements
    lines = content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # Title (# heading)
        if line.startswith('# '):
            title = line.replace('# ', '').strip()
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 0.15*inch))
            i += 1
        
        # Heading 1 (## heading)
        elif line.startswith('## '):
            heading = line.replace('## ', '').strip()
            story.append(Spacer(1, 0.1*inch))
            story.append(Paragraph(heading, heading1_style))
            i += 1
        
        # Heading 2 (### heading)
        elif line.startswith('### '):
            heading = line.replace('### ', '').strip()
            story.append(Spacer(1, 0.08*inch))
            story.append(Paragraph(heading, heading2_style))
            i += 1
        
        # Page break indicator
        elif line.strip() == '---' and i > 0:
            story.append(PageBreak())
            i += 1
        
        # Code block
        elif line.strip().startswith('```'):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            code_text = '\n'.join(code_lines)
            code_style = ParagraphStyle(
                'Code',
                parent=styles['BodyText'],
                fontName='Courier',
                fontSize=8,
                leftIndent=20,
                rightIndent=20,
                spaceAfter=8,
                backColor=colors.HexColor('#f5f5f5'),
                borderColor=colors.HexColor('#cccccc'),
                borderWidth=1,
                borderPadding=10
            )
            # Limit code block length
            if len(code_text) > 500:
                code_text = code_text[:500] + '\n... [truncated] ...'
            story.append(Paragraph(code_text.replace('\n', '<br/>'), code_style))
            story.append(Spacer(1, 0.08*inch))
            i += 1
        
        # Table marker
        elif '|' in line and i + 1 < len(lines) and '|' in lines[i + 1]:
            table_data = []
            # Get header
            headers = [h.strip() for h in line.split('|')[1:-1]]
            table_data.append(headers)
            i += 1
            # Skip separator
            i += 1
            # Get rows
            while i < len(lines) and '|' in lines[i]:
                row = [c.strip() for c in lines[i].split('|')[1:-1]]
                if len(row) == len(headers):
                    table_data.append(row)
                i += 1
            
            # Create table
            if len(table_data) > 1:
                table = Table(table_data, colWidths=[1.2*inch]*len(headers))
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003399')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')])
                ]))
                story.append(table)
                story.append(Spacer(1, 0.15*inch))
        
        # Regular paragraph
        elif line.strip() and not line.startswith('#'):
            # Skip table separators and other special lines
            if not line.strip().startswith('|') and not line.strip().startswith('```'):
                story.append(Paragraph(line, body_style))
            i += 1
        
        # Empty lines
        elif not line.strip():
            story.append(Spacer(1, 0.05*inch))
            i += 1
        
        else:
            i += 1

    # Build PDF
    try:
        doc.build(story)
        print(f"✓ PDF generated successfully: {pdf_path}")
        return True
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return False

if __name__ == "__main__":
    success = generate_pdf()
    sys.exit(0 if success else 1)
