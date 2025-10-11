"""
Test PDF upload to V2 Research Agent
"""
import requests
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter


def create_test_pdf():
    """Create a simple test PDF in memory."""
    buffer = io.BytesIO()
    
    # Create PDF
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # Page 1
    c.drawString(100, 750, "Tesla Model Y Specifications")
    c.drawString(100, 700, "")
    c.drawString(100, 680, "Range: 330 miles (531 km)")
    c.drawString(100, 660, "Top Speed: 135 mph (217 km/h)")
    c.drawString(100, 640, "Acceleration: 0-60 mph in 4.8 seconds")
    c.drawString(100, 620, "Battery: 75 kWh")
    c.drawString(100, 600, "Seating: 5 adults + 2 children")
    c.drawString(100, 580, "Cargo: 76 cubic feet with seats folded")
    c.showPage()
    
    # Page 2
    c.drawString(100, 750, "Tesla Model Y Features")
    c.drawString(100, 700, "")
    c.drawString(100, 680, "- Autopilot capability")
    c.drawString(100, 660, "- All-wheel drive")
    c.drawString(100, 640, "- Premium audio system")
    c.drawString(100, 620, "- Glass roof")
    c.drawString(100, 600, "- Over-the-air updates")
    c.showPage()
    
    c.save()
    buffer.seek(0)
    return buffer


def test_upload():
    """Test uploading PDF to V2 API."""
    print("Creating test PDF...")
    pdf_buffer = create_test_pdf()
    
    print("Uploading to V2 API...")
    
    url = "http://localhost:8000/api/v2/documents/upload"
    files = {'file': ('tesla_test.pdf', pdf_buffer, 'application/pdf')}
    
    response = requests.post(url, files=files)
    
    print(f"\nStatus Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"OK Upload successful!")
        print(f"Document ID: {data.get('document_id')}")
        print(f"Title: {data.get('title')}")
        print(f"Pages: {data.get('page_count')}")
        print(f"Chunks: {data.get('chunks_count')}")
        print(f"Loaded in Research Agent: {data.get('loaded_in_research_agent')}")
        return True
    else:
        print(f"ERROR Upload failed: {response.text}")
        return False


def test_chat_with_pdf():
    """Test chatting with the uploaded PDF."""
    print("\n" + "="*50)
    print("Testing chat with PDF...")
    print("="*50)
    
    url = "http://localhost:8000/api/v2/chat"
    data = {
        "message": "What is the range of Tesla Model Y?",
        "top_k": 3
    }
    
    response = requests.post(url, json=data)
    
    print(f"\nStatus Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\nQuestion: What is the range of Tesla Model Y?")
        print(f"\nAnswer: {result.get('answer')[:300]}...")
        print(f"\nAgents used: {result.get('tools_used')}")
        print(f"Sources: {len(result.get('sources', []))}")
        
        # Show sources
        for i, source in enumerate(result.get('sources', []), 1):
            print(f"\nSource {i}: {source.get('type')}")
            if source.get('type') == 'pdf':
                print(f"  Document: {source.get('document_title')}")
        
        return True
    else:
        print(f"ERROR Chat failed: {response.text}")
        return False


if __name__ == "__main__":
    print("="*50)
    print("V2 PDF Upload & Chat Test")
    print("="*50)
    
    # Test upload
    upload_success = test_upload()
    
    if upload_success:
        # Test chat
        test_chat_with_pdf()
    
    print("\n" + "="*50)
    print("Test Complete")
    print("="*50)

