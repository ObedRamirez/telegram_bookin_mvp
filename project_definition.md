# Smart Secretary via Telegram (MVP) for **Dentists and General Practitioners**

A 100% automated scheduling system in Google Calendar, with button-based confirmations and administrative data capture (no clinical data). It leverages interactive messages (lists/buttons) so patients can quickly "find and select" options, and quick replies to standardize frequent office responses.

## Who It's For and What It Solves

For small/medium practices that currently waste time on Telegram coordinating schedules and confirmations, and want to convert chats into confirmed appointments without human intervention. Interactive messages allow replacing back-and-forth texting with structured selection (menu, service, time slot), and can be dynamically populated (for example, list of available times).

## Product (3 Wedges)

### Wedge 1 — Scheduling and Rescheduling (Auto-booking)

- Intent menu with buttons: **Schedule**, Reschedule, Cancel, Pricing, Location, Speak with human.
- Service selection (list) and proposal of 3–6 valid time slots (dynamic list) calculated with practice rules.
- Instant confirmation: create/update event in Google Calendar with consistent fields (service, "new/existing", phone, administrative notes).

**Default Durations (your decision):**
- Dentist: 60 minutes per appointment.
- General practitioner: 30 minutes per appointment.

### Wedge 2 — Reminders (No Waitlist)

- Automatic reminders with buttons to reduce friction: e.g., T-24h and T-2h with **Confirm / Reschedule / Cancel**.
- If the patient reschedules or cancels, the event updates in the calendar immediately (no waitlist backfill, due to MVP scope).

**Policy (your decision):** "Please notify us as soon as possible."

### Wedge 3 — Administrative Intake (No Clinical Data)

Structured pre-appointment flow to save reception time and reduce errors:
- First and last name (for the event).
- First time? (yes/no).
- Service (dentist / general consultation) and time preference (morning/afternoon).
- Invoice (yes/no) and minimal data if applicable (tax ID and email).
- Location: if the practice requires it, you can request "Send location" with an interactive location request message.

## Telegram Experience (Script-Friendly)

### 1) First Contact (Patient)

"Hi! I'm the practice assistant 😊 What would you like to do today?"  
Buttons: Schedule / Reschedule / Cancel / Pricing / Location / Speak with human.

### 2) Schedule (100% Automatic)

1. "Perfect. What do you need?" → List: Dentist (1 hour) / General consultation (30 min).  
2. "Choose an available time:" → List (3–6 options, generated in real-time).
3. "Done ✅ Your appointment is set for *{day} {time}*. Would you like me to send you a reminder?" → Buttons: Yes / No.

### 3) Reminder (T-24h)

"Hello 👋 I'm writing to confirm your appointment tomorrow at *{time}*. Will you be able to make it?"  
Buttons: Confirm / Reschedule / Cancel.

### 4) Location / Hours / Repeated Info (Quick Replies)

The practice can save shortcuts for frequent messages (quick replies), and Telegram also allows creating quick replies with profile information such as hours and address.

## Practice Configuration (Telegram Onboarding)

The assistant gathers a "Practice Definition" via chat (5–10 min) and from there restricts all appointments offered:
- Profile: name, address, link/pin, phone numbers, emergency note.
- Hours by day + lunch break + last bookable time + same-day cutoff.
- Rules: default duration by appointment type (60/30), buffer (if applicable), closed days/exceptions.
- Policy: "Please notify us as soon as possible" (used in confirmations/cancellations and quick replies).

