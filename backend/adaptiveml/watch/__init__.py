"""Live detection on this computer: read real connections, judge each one, ask a person, learn.

    reader.py       reads packets (the only part with administrator rights)
    link.py         starts the reader with the person's permission and receives its records
    connections.py  turns packets into finished connections with the dataset's 83 numbers
    senders.py      how busy each sender is: three more numbers
    detector.py     ours, live: judges, asks, learns
    once.py         the detector it is compared with: a deep network that learned once
    practice.py     a small practice network inside the laptop: a website, visitors, safe attackers
    score.py        what each detector said against what really happened
    session.py      runs all of it, each part in its own process
"""
