# TSC meetings

Historical minutes are organized by year. [2024](2024/) · [2025](2025/) · [2026](2026/).

## 2027 meetings

Meetings are scheduled for the third Tuesday of each month from January through November at 19:00 UAE time (UTC+04:00): 19 January, 16 February, 16 March, 20 April, 18 May, 15 June, 20 July, 17 August, 21 September, 19 October and 16 November. There is no December meeting. [Join the meeting](https://meet.google.com/odd-avej-kdr). The public schedule and automatic next-meeting selection use [schedule-2027.json](schedule-2027.json).

Planned agendas are available for each scheduled 2027 meeting. New eligible TSC nominations are added to the next upcoming agenda as proposed discussion items.

The meetings page displays its next-meeting block from [next-meeting.json](next-meeting.json). When a meeting is planned, replace `null` with an object such as:

```json
{
  "startsAt": "2027-01-15T15:00:00+04:00",
  "endsAt": "2027-01-15T16:00:00+04:00",
  "details": "Online; participation details will be announced.",
  "agendaUrl": "https://example.org/agenda",
  "joinUrl": "https://example.org/meeting"
}
```

The example is illustrative, not a scheduled meeting. Use a date and time with an explicit UTC offset, or add `"timeZone"` with an IANA time zone name such as `"Asia/Dubai"` or `"Europe/Helsinki"` and write local times without an offset. With a time zone, each date gets the offset in force on that day, so daylight-saving changes are handled for you; an offset that is written out must match the zone on that date, and a local time skipped or repeated by a clock change must be written with its offset. `schedule-2027.json` accepts the same `timeZone` field for all of its dates. `endsAt`, `details`, and the HTTPS links are optional. Once the meeting ends (or at the end of its local day if no end is provided), the daily site refresh selects the next scheduled meeting, if available, or returns the block to its unannounced state.

The site build also publishes calendar files from the same data: one per meeting at `/governance/tsc/meetings/calendar/tsc-YYYY-MM-DD.ics` and a subscribable series of meetings that have not yet ended at `/governance/tsc/meetings/tsc-meetings.ics`. Times are written in UTC; a meeting without `endsAt` is listed as one hour long. An announced next meeting overrides the scheduled meeting on the same local date across the page, calendars, and nomination agenda. The calendar series is refreshed when the site is rebuilt.

For a meeting agenda prepared in advance, add `<!-- meeting-status: planned -->` to its Markdown file so the index labels it as a planned meeting. Use `<!-- meeting-status: confirmed -->` when the meeting is confirmed. After the meeting, update the document with its notes and remove the marker when the minutes are ready.
