# Dog Health Manager

This repository contains a simple command-line application that helps you
track important aspects of your dog's health.  The data is stored locally in
`dog_health_data.json`, making it easy to keep records of weight
measurements, vaccinations, medications and vet visits.

## Getting started

1. Ensure you have Python 3.8 or later installed.
2. Run the application from the project root:

   ```bash
   python dog_health_app.py
   ```

3. Use the menu to register your dog and record health information.  The
   application automatically saves updates to `dog_health_data.json` so your
   progress is preserved between sessions.

## Features

- Register multiple dogs with optional breed, birthdate and notes.
- Record weight entries, vaccinations, medications and vet visits.
- View a summarized report including upcoming reminders for due vaccines,
  medication end dates and sudden weight changes.