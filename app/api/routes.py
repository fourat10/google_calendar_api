from fastapi import APIRouter
from app.models.event import Event, EventListRequest
from app.services.calendar_service import create_event, get_events

router = APIRouter()


@router.post("/create_event")
def add_event(event: Event):
    result = create_event(
        event.summary,
        event.description,
        event.start_time,
        event.duration_minutes,
        event.guests  # pass the guests list
    )
    return {
        "status": "success",
        "event_id": result.get('id'),
        "html_link": result.get('htmlLink'),
        "meet_link": result.get('conferenceData', {}).get('entryPoints', [{}])[0].get('uri')  # Meet URL
    }


@router.post("/get_events")
def list_events(request: EventListRequest):
    """
    Get all events from now until the specified end date
    """
    events = get_events(
        end_date=request.end_date,
        max_results=request.max_results
    )

    return {
        "status": "success",
        "total_events": len(events),
        "events": events
    }


@router.get("/get_events")
def list_events_simple(end_date: str, max_results: int = 100):
    """
    Alternative GET endpoint for fetching events
    """
    events = get_events(
        end_date=end_date,
        max_results=max_results
    )

    return {
        "status": "success",
        "total_events": len(events),
        "events": events
    }