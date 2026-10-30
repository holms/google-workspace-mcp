"""Google Slides MCP tools."""

from typing import Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def read_google_slides(presentation_id: str) -> Dict[str, Any]:
        """Read the content of a Google Slides presentation, including text on each slide."""
        service = build('slides', 'v1', credentials=get_creds())
        pres = service.presentations().get(presentationId=presentation_id).execute()
        slides = []
        for slide in pres.get('slides', []):
            texts = []
            for element in slide.get('pageElements', []):
                if 'shape' in element and 'text' in element['shape']:
                    for text_el in element['shape']['text'].get('textElements', []):
                        if 'textRun' in text_el:
                            texts.append(text_el['textRun'].get('content', ''))
            slides.append({
                "objectId": slide.get('objectId'),
                "text": ' '.join(texts).strip()
            })
        return {
            "presentationId": pres.get('presentationId'),
            "title": pres.get('title', ''),
            "slideCount": len(slides),
            "slides": slides
        }

    @mcp.tool()
    def create_google_slides(title: str) -> Dict[str, str]:
        """Create a new Google Slides presentation and return its ID."""
        service = build('slides', 'v1', credentials=get_creds())
        pres = service.presentations().create(body={'title': title}).execute()
        return {"presentationId": pres.get('presentationId'), "title": title}

    @mcp.tool()
    def add_slide_with_text(presentation_id: str, title: str, body_text: str = "") -> Dict[str, Any]:
        """Add a new slide with a title and optional body text to a Google Slides presentation."""
        service = build('slides', 'v1', credentials=get_creds())
        requests = [{
            'createSlide': {
                'slideLayoutReference': {
                    'predefinedLayout': 'TITLE_AND_BODY'
                }
            }
        }]
        batch = service.presentations().batchUpdate(presentationId=presentation_id, body={'requests': requests}).execute()
        slide_id = batch['replies'][0]['createSlide']['objectId']

        pres = service.presentations().get(presentationId=presentation_id).execute()
        slide = next(s for s in pres['slides'] if s['objectId'] == slide_id)

        title_id = None
        body_id = None
        for el in slide.get('pageElements', []):
            ph = el.get('shape', {}).get('placeholder', {})
            if ph.get('type') == 'TITLE':
                title_id = el['objectId']
            elif ph.get('type') == 'BODY':
                body_id = el['objectId']

        text_requests = []
        if title_id:
            text_requests.append({
                'insertText': {
                    'objectId': title_id,
                    'text': title,
                    'insertionIndex': 0
                }
            })
        if body_id and body_text:
            text_requests.append({
                'insertText': {
                    'objectId': body_id,
                    'text': body_text,
                    'insertionIndex': 0
                }
            })

        if text_requests:
            service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={'requests': text_requests}
            ).execute()

        return {"presentationId": presentation_id, "slideId": slide_id, "title": title}

    @mcp.tool()
    def delete_slide(presentation_id: str, slide_object_id: str) -> Dict[str, str]:
        """Delete a slide from a Google Slides presentation by its object ID."""
        service = build('slides', 'v1', credentials=get_creds())
        requests = [{'deleteObject': {'objectId': slide_object_id}}]
        service.presentations().batchUpdate(presentationId=presentation_id, body={'requests': requests}).execute()
        return {"presentationId": presentation_id, "deletedSlideId": slide_object_id}

    @mcp.tool()
    def update_slide_text(presentation_id: str, slide_object_id: str, text_object_id: str, new_text: str) -> Dict[str, str]:
        """Update text in a specific text box on a slide. Deletes existing text first, then inserts new."""
        service = build('slides', 'v1', credentials=get_creds())
        requests = [{
            'deleteText': {
                'objectId': text_object_id,
                'textRange': {'type': 'ALL'}
            }
        }, {
            'insertText': {
                'objectId': text_object_id,
                'text': new_text,
                'insertionIndex': 0
            }
        }]
        service.presentations().batchUpdate(presentationId=presentation_id, body={'requests': requests}).execute()
        return {"presentationId": presentation_id, "textObjectId": text_object_id, "status": "updated"}
