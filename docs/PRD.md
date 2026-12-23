# COLLABDOCS
## Product Requirements Document (PRD)

**Project Name:** CollabDocs  
**Product Type:** Collaborative Document Management and Editing Platform  
**Version:** 1.0  
**Status:** Development  
**Prepared For:** Ajaia LLC – AI-Native Full Stack Developer Assignment  
**Technology:** React.js, Python, FastAPI, SQLite, Tiptap

---

# 1. PRODUCT OVERVIEW

## 1.1 Introduction

CollabDocs is a lightweight, browser-based collaborative document editor inspired by Google Docs.

It allows users to create, edit, format, save, organize, import and share documents through a simple and intuitive interface.

The platform provides essential document management and collaboration capabilities without the complexity of enterprise-level document editing software.

Users can create personal documents, import existing text files, edit content using rich-text formatting tools and share documents with other registered users.

The application is designed to demonstrate practical full-stack engineering, product thinking, database management, file handling, access control and responsible AI-assisted development.

## 1.2 Product Vision

To provide a simple and accessible collaborative workspace where individuals and small teams can create, manage and share documents efficiently.

## 1.3 Problem Statement

Individuals and small teams frequently need to create, organize and share documents.

However, document management workflows can become unnecessarily complicated when users only need basic editing, storage and collaboration functionality.

CollabDocs addresses this problem by providing:

- Simple document creation.
- Browser-based rich-text editing.
- Automatic document saving.
- File importing.
- Document sharing.
- Ownership and permission management.
- Persistent document storage.

## 1.4 Proposed Solution

CollabDocs provides a centralized document workspace.

Users can log in, access their dashboard, create documents, edit content, import supported files and share documents with collaborators.

The backend manages document storage, authentication, validation and access permissions.

The database preserves document content, formatting information and sharing relationships.

---

# 2. PRODUCT OBJECTIVES

The primary objectives are:

1. Build a functional collaborative document editor.
2. Provide a simple and intuitive document editing experience.
3. Support essential rich-text formatting.
4. Persist documents and formatting across browser refreshes.
5. Allow users to import existing text files.
6. Implement document ownership and sharing.
7. Prevent unauthorized document access.
8. Provide reliable backend APIs.
9. Deploy an accessible application.
10. Demonstrate responsible AI-assisted development.

---

# 3. TARGET USERS

## 3.1 Primary Users

### Individual Users
People who need a simple platform to create and manage personal documents.

### Small Teams
Teams that need to share and collaboratively edit internal documents.

### Students
Students who need to create notes, assignments and project documentation.

## 3.2 User Roles

The initial application supports the following roles.

| Role | Description |
|---|---|
| Owner | Creates and manages a document |
| Editor | Receives permission to view and modify a shared document |
| Viewer | Receives permission to view a shared document |

An owner has complete control over their document and sharing permissions.

An editor can modify document content but cannot change ownership or grant access.

A viewer can read document content without modifying it.

---

# 4. PRODUCT SCOPE

## 4.1 Version 1.0 – Core Features

The initial release includes:

- User authentication.
- User dashboard.
- Document creation.
- Document editing.
- Document renaming.
- Rich-text formatting.
- Automatic saving.
- Document reopening.
- TXT file importing.
- Markdown file importing.
- Document sharing.
- Ownership management.
- Viewer and editor permissions.
- Persistent database storage.
- Basic automated testing.
- Public deployment.

## 4.2 Features Excluded from Initial Release

To maintain a realistic development scope, the following features are excluded:

- Real-time simultaneous editing.
- Voice and video collaboration.
- Comments and suggestions.
- Advanced version history.
- Offline editing.
- Enterprise organization management.
- Complex access policies.
- AI-powered document generation.
- Advanced document export.

These features may be considered for future releases.

---

# 5. FUNCTIONAL REQUIREMENTS

# 5.1 USER AUTHENTICATION

## Description

Authentication allows users to access their personal and shared documents securely.

## Requirements

- Users can log in using email and password.
- Users can log out.
- The application identifies the authenticated user.
- Each document is associated with an owner.
- Users cannot access documents without permission.
- Passwords must be securely hashed before storage.

## Login Workflow

1. User opens CollabDocs.
2. Login screen appears.
3. User enters email and password.
4. Frontend sends authentication request.
5. Backend validates credentials.
6. Backend creates an authenticated session or issues an access token.
7. User is redirected to the dashboard.

## Demo Accounts

Two seeded accounts will be provided for evaluation.

| Name | Email | Role |
|---|---|---|
| Bilna | bilna@example.com | Demo user |
| Anjali | anjali@example.com | Demo collaborator |

Actual passwords will be documented separately in the submission README.

---

# 5.2 DOCUMENT DASHBOARD

## Description

The dashboard provides a centralized location for accessing personal and shared documents.

## Dashboard Components

### Navigation Sidebar

- Home.
- My Documents.
- Shared with Me.
- Logout.

### Main Content

- Welcome message.
- Search bar.
- Create Document button.
- Upload File button.
- Document listing.

### My Documents

Displays documents owned by the authenticated user.

Each document displays:

- Document title.
- Last modified date.
- Owner.
- Available actions.

### Shared with Me

Displays documents shared by other users.

Each document displays:

- Document title.
- Document owner.
- Permission level.
- Last modified date.

## Dashboard Actions

Users can:

- Create a document.
- Open a document.
- Search documents.
- Upload a supported file.
- View shared documents.

---

# 5.3 DOCUMENT CREATION

## Description

Users can create new documents from the dashboard.

## Requirements

- A Create Document button must be available.
- A new document must receive a default title.
- The authenticated user becomes its owner.
- Newly created documents must be stored in the database.
- The editor must open after successful creation.

## Workflow

1. User clicks Create Document.
2. Frontend sends a creation request.
3. Backend identifies the authenticated user.
4. Backend creates a database record.
5. Backend returns the new document ID.
6. Frontend opens the document editor.

## Default Title

Untitled Document

---

# 5.4 DOCUMENT EDITING

## Description

Users can edit document content through a browser-based rich-text editor.

## Editor Technology

Tiptap.

## Supported Formatting

### Text Formatting

- Bold.
- Italic.
- Underline.
- Headings.
- Paragraphs.

### Lists

- Bulleted lists.
- Numbered lists.

## Editor Components

- Editable document title.
- Formatting toolbar.
- Main editing area.
- Save status indicator.
- Share button.
- Dashboard navigation.

## Requirements

- Users can enter text.
- Users can select and format text.
- Users can create headings.
- Users can create lists.
- Users can edit existing content.
- Formatting must remain preserved after saving.
- Users with editor permissions can modify shared documents.
- Viewers cannot modify document content.

## Content Storage

The editor's structured JSON representation will be stored in the database.

This preserves formatting and document structure.

---

# 5.5 DOCUMENT RENAMING

## Description

Document owners can change document titles.

## Requirements

- Document title must be editable.
- Empty titles must be rejected or replaced with a default.
- Updated titles must be saved in the database.
- The dashboard must display the new title.

## Workflow

1. User clicks the document title.
2. User enters a new title.
3. Frontend sends a rename request.
4. Backend validates the request.
5. Database updates the title.
6. Frontend displays the updated title.

For the initial version, only document owners can rename documents.

---

# 5.6 AUTOMATIC SAVING

## Description

The application automatically saves document changes.

## Requirements

- Changes must trigger automatic saving.
- A debounce mechanism should prevent excessive API requests.
- Saving must happen without interrupting typing.
- The interface must display saving status.
- Failed save operations must produce an error message.
- Document content must persist after refreshing the browser.

## Save States

| State | UI Display |
|---|---|
| Editing | Editing... |
| Saving | Saving... |
| Successful | Saved |
| Failed | Save failed |

## Workflow

1. User modifies document content.
2. Frontend detects changes.
3. A short debounce delay begins.
4. Frontend sends updated content.
[The source PRD provided in the workspace ends here, mid-step. The detailed implementation requirements were provided in the project brief.]