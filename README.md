# Outline
Making my life easier

# Outline

Outline is an AI-powered workspace designed to help users organize, understand, and interact with their notes and study materials.

The project started as a study-focused application, but the long-term vision is a flexible AI workspace that can organize almost any type of information.

---

# Core Vision

Users can create their own hierarchical workspace structure.

Example:

```text
Year 1
└── Period 1
    └── Databases
```

But the structure is fully customizable and not limited to studies.

Users could also create structures like:

```text
Work
└── Startup Ideas
```

or

```text
Personal
└── Gym Notes
```

The system is designed around flexible nested spaces instead of hardcoded categories.

---

# Main Idea

The user can:

- Write notes directly inside the app
- Upload handwritten notes or images
- Upload PDFs or text
- Organize everything into nested spaces/folders

AI will then be able to:

- Summarize notes
- Extract important concepts
- Detect and save formulas
- Explain formulas and constants
- Generate structured study material
- Create simplified summaries
- Potentially generate practice questions later

---

# Long-Term Direction

The long-term goal is to create a workspace that feels like a mix of:

- AI assistant
- note-taking app
- study workspace
- file system
- knowledge organization tool

The project may eventually support:

- Tablet support
- Mobile support
- Stylus handwritten notes
- AI handwriting interpretation
- Cross-device syncing
- AI-powered search
- Flashcard generation
- Smart recommendations
- Calendar/task integration

---

# Technical Direction

Current stack:

- FastAPI
- PostgreSQL
- SQLAlchemy
- Python

Planned additions:

- Alembic migrations
- Authentication system
- AI integrations
- File uploads
- OCR / handwriting recognition
- Frontend framework later if needed

---

# Database Philosophy

Instead of hardcoding structures like:

- Year
- Period
- Course

the project uses flexible nested "spaces".

A space can contain other spaces, similar to folders in a file system.

This allows users to build their own organizational structures freely.

---

# Current Status

Current work focuses on:

- Backend architecture
- PostgreSQL setup
- Database models
- Flexible nested workspace structure
- Learning scalable backend design

Frontend and AI functionality will come later.