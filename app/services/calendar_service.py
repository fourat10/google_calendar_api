import os
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import random
import pytz

SCOPES = ['https://www.googleapis.com/auth/calendar']

# Use a fixed port for OAuth redirect
OAUTH_PORT = 8080


def get_calendar_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            # FIX: use a fixed port that matches the redirect URI in credentials.json
            creds = flow.run_local_server(port=OAUTH_PORT)
        with open('token.json', 'w') as token_file:
            token_file.write(creds.to_json())

    service = build('calendar', 'v3', credentials=creds)
    return service


def create_event(summary: str, description: str, start_time: str, duration_minutes: int, guests: list = None):
    service = get_calendar_service()
    guests = guests or []

    # Set Tunis timezone
    tunisia_tz = pytz.timezone("Africa/Tunis")
    start_dt = datetime.fromisoformat(start_time)
    start_dt = tunisia_tz.localize(start_dt)
    end_dt = start_dt + timedelta(minutes=duration_minutes)

    # Build event body
    event_body = {
        'summary': summary,
        'description': description,
        'start': {'dateTime': start_dt.isoformat(), 'timeZone': 'Africa/Tunis'},
        'end': {'dateTime': end_dt.isoformat(), 'timeZone': 'Africa/Tunis'},
    }

    # Add guests if provided
    if guests:
        event_body['attendees'] = [{'email': email} for email in guests]
        event_body['conferenceData'] = {
            'createRequest': {
                'requestId': f"meet-{random.randint(1000, 9999)}",
                'conferenceSolutionKey': {'type': 'hangoutsMeet'}
            }
        }

    try:
        print("🔄 Creating event...")

        # Create the event with notifications
        if guests:
            created_event = service.events().insert(
                calendarId='primary',
                body=event_body,
                conferenceDataVersion=1,
                sendUpdates='all'  # This sends email invitations
            ).execute()
        else:
            created_event = service.events().insert(
                calendarId='primary',
                body=event_body
            ).execute()

        print("✅ Event created successfully!")
        print(f"📅 Event ID: {created_event.get('id')}")
        print(f"🔗 Event Link: {created_event.get('htmlLink')}")

        if guests:
            # Get Meet link from different possible locations
            meet_link = (created_event.get('hangoutLink') or
                         created_event.get('conferenceData', {}).get('entryPoints', [{}])[0].get('uri') or
                         "No Meet link generated")

            print(f"🎥 Google Meet Link: {meet_link}")
            print(f"👥 Guests invited: {', '.join(guests)}")
            print("📧 Email invitations should be sent to all guests!")

            # Check if attendees were actually added
            attendees = created_event.get('attendees', [])
            if attendees:
                print(f"✅ Confirmed attendees in event: {len(attendees)}")
                for attendee in attendees:
                    print(f"   - {attendee['email']} (Response: {attendee.get('responseStatus', 'no response')})")
            else:
                print("❌ No attendees found in created event")

        return created_event

    except Exception as e:
        print(f"❌ Error creating event: {e}")
        # Try without conference data if it fails
        if "conferenceData" in str(e):
            print("Trying without Google Meet...")
            event_body.pop('conferenceData', None)
            created_event = service.events().insert(
                calendarId='primary',
                body=event_body,
                sendUpdates='all'
            ).execute()
            return created_event
        raise e


def get_events(end_date: str, max_results: int = 100):
    """
    Fetch events from now until the specified end date

    Args:
        end_date (str): End date in format YYYY-MM-DDTHH:MM:SS
        max_results (int): Maximum number of events to return

    Returns:
        list: List of events with relevant information
    """
    service = get_calendar_service()

    # Set Tunis timezone
    tunisia_tz = pytz.timezone("Africa/Tunis")

    # Current time in Tunis timezone
    now = datetime.now(tunisia_tz).isoformat()

    # Parse and localize end date
    end_dt = datetime.fromisoformat(end_date)
    end_dt = tunisia_tz.localize(end_dt)
    end_dt_iso = end_dt.isoformat()

    print(f"📅 Fetching events from {now} to {end_dt_iso}")

    try:
        events_result = service.events().list(
            calendarId='primary',
            timeMin=now,
            timeMax=end_dt_iso,
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()

        events = events_result.get('items', [])

        print(f"✅ Found {len(events)} events")

        # Format the response
        formatted_events = []
        for event in events:
            event_data = {
                'id': event.get('id'),
                'summary': event.get('summary', 'No Title'),
                'description': event.get('description', ''),
                'start': event.get('start', {}),
                'end': event.get('end', {}),
                'htmlLink': event.get('htmlLink'),
                'status': event.get('status'),
                'location': event.get('location', ''),
                'hangoutLink': event.get('hangoutLink'),  # Google Meet link
                'conferenceData': event.get('conferenceData', {}),
                'attendees': event.get('attendees', [])
            }
            formatted_events.append(event_data)

        return formatted_events

    except Exception as e:
        print(f"❌ Error fetching events: {e}")
        raise e