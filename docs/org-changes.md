# Changes made to the demo org for Permit Copilot

- 2026-12-15: Deactivated flow `gps_New_Visit_Notification` (record-triggered, Visit create).
  It only sends a notification; its recipientIds was invalid for seed Visits and rolled back
  the insert. Reactivate it if a demo needs visit notifications.