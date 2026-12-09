# agent/

The LiveKit voice worker. It joins a call room, turns speech into text, passes each turn to
`core.InterviewController`, and speaks the reply. It holds no interview logic of its own.

Built in Phase 4. Its packages (`livekit-agents`) are added then, pinned.
