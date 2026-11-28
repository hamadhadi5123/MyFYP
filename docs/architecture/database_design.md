# Database Design Specification

## 1. Overview
The database engine for DataMind is **SQLite 3**. SQLite is serverless, zero-configuration, embeds directly in the desktop runtime, and requires no external daemon.

Database file: `data/datamind.db`

---

## 2. Entity Relationship Model (ERD)

```mermaid
erDiagram
    USERS ||--|| USER_SETTINGS : has
    USERS ||--o{ DATASETS : owns
    USERS ||--o{ CONVERSATIONS : creates
    USERS ||--o{ LEARNING_PROGRESS : tracks
    DATASETS ||--o{ CONVERSATIONS : relates_to
    CONVERSATIONS ||--o{ MESSAGES : contains

    USERS {
        INTEGER id PK
        TEXT full_name
        TEXT email UK
        TEXT password_hash
        TEXT password_salt
        TEXT created_at
        TEXT updated_at
        INTEGER is_active
    }

    DATASETS {
        INTEGER id PK
        INTEGER user_id FK
        TEXT name
        TEXT original_filename
        TEXT stored_path
        TEXT file_type
        INTEGER row_count
        INTEGER column_count
        TEXT uploaded_at
    }

    CONVERSATIONS {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER dataset_id FK
        TEXT title
        INTEGER autonomy_level
        TEXT created_at
        TEXT updated_at
    }

    MESSAGES {
        INTEGER id PK
        INTEGER conversation_id FK
        TEXT role
        TEXT content
        TEXT created_at
    }

    LEARNING_PROGRESS {
        INTEGER id PK
        INTEGER user_id FK
        TEXT activity_type
        TEXT activity_name
        REAL score
        REAL total_score
        INTEGER completed
        TEXT created_at
    }

    USER_SETTINGS {
        INTEGER id PK
        INTEGER user_id FK, UK
        TEXT theme
        INTEGER autonomy_level
        TEXT created_at
        TEXT updated_at
    }
```

---

## 3. Table Schema Definitions

### 3.1 `users`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique student identifier |
| `full_name` | TEXT | NOT NULL | User's full name |
| `email` | TEXT | NOT NULL UNIQUE COLLATE NOCASE | Unique email address |
| `password_hash`| TEXT | NOT NULL | 64-character hex PBKDF2 hash |
| `password_salt`| TEXT | NOT NULL | 64-character hex cryptographic salt |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Account creation timestamp |
| `updated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Last profile update timestamp |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 | 1 for active, 0 for deactivated |

### 3.2 `datasets`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique dataset identifier |
| `user_id` | INTEGER | NOT NULL, REFERENCES users(id) ON DELETE CASCADE | Owner user ID |
| `name` | TEXT | NOT NULL | Human-readable dataset name |
| `original_filename` | TEXT | NOT NULL | Original uploaded filename |
| `stored_path` | TEXT | NOT NULL | Safe path on local disk |
| `file_type` | TEXT | NOT NULL | File extension ('csv', 'xlsx', 'xls') |
| `row_count` | INTEGER | NOT NULL DEFAULT 0 | Total number of data rows |
| `column_count` | INTEGER | NOT NULL DEFAULT 0 | Total number of data columns |
| `uploaded_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Upload timestamp |

### 3.3 `conversations`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique conversation ID |
| `user_id` | INTEGER | NOT NULL, REFERENCES users(id) ON DELETE CASCADE | Student user ID |
| `dataset_id` | INTEGER | NULL, REFERENCES datasets(id) ON DELETE SET NULL | Optional referenced dataset |
| `title` | TEXT | NOT NULL DEFAULT 'New Conversation' | Thread title |
| `autonomy_level`| INTEGER | NOT NULL DEFAULT 2 | Active Autonomy Dial level (1, 2, or 3) |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Conversation creation timestamp |
| `updated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Last message timestamp |

### 3.4 `messages`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique message ID |
| `conversation_id` | INTEGER | NOT NULL, REFERENCES conversations(id) ON DELETE CASCADE | Parent conversation |
| `role` | TEXT | NOT NULL | 'user', 'assistant', or 'system' |
| `content` | TEXT | NOT NULL | Content text |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Timestamp of message |

### 3.5 `learning_progress`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Progress record ID |
| `user_id` | INTEGER | NOT NULL, REFERENCES users(id) ON DELETE CASCADE | Student ID |
| `activity_type`| TEXT | NOT NULL | 'upload', 'analysis', 'visualization', 'quiz' |
| `activity_name`| TEXT | NOT NULL | Descriptive activity name |
| `score` | REAL | DEFAULT NULL | Scored points if applicable |
| `total_score` | REAL | DEFAULT NULL | Maximum possible points |
| `completed` | INTEGER | NOT NULL DEFAULT 1 | 1 for completed, 0 for ongoing |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Timestamp recorded |

### 3.6 `user_settings`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Settings ID |
| `user_id` | INTEGER | NOT NULL UNIQUE, REFERENCES users(id) ON DELETE CASCADE | Owner user ID |
| `theme` | TEXT | NOT NULL DEFAULT 'dark' | UI Theme ('dark' or 'light') |
| `autonomy_level`| INTEGER | NOT NULL DEFAULT 2 | Default Autonomy Dial level (1, 2, 3) |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| `updated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Last modification timestamp |

---

## 4. Key Performance Indexes
- `idx_users_email` on `users(email)`
- `idx_datasets_user_id` on `datasets(user_id)`
- `idx_conversations_user_id` on `conversations(user_id)`
- `idx_messages_conversation_id` on `messages(conversation_id)`
- `idx_learning_progress_user_id` on `learning_progress(user_id)`
- `idx_user_settings_user_id` on `user_settings(user_id)`
