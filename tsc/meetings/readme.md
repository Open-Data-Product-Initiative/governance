# TSC meetings

Historical minutes are organized by year. [2024](2024/) · [2025](2025/) · [2026](2026/).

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

The example is illustrative, not a scheduled meeting. Use a date and time with an explicit UTC offset; `endsAt`, `details`, and the HTTPS links are optional. Once the meeting ends (or at the end of its local day if no end is provided), the daily site refresh returns the block to its unannounced state until another meeting is entered.

For a meeting agenda prepared in advance, add `<!-- meeting-status: planned -->` to its Markdown file so the index labels it as a planned meeting. After the meeting, update the document with its notes and remove the marker when the minutes are ready.
