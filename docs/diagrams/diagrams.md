# System Diagrams & Visual Models

## 1. High-Level Use Case Diagram

```mermaid
flowchart LR
    Student((Student))

    subgraph Authentication
        UC1[Register Account]
        UC2[Log In]
        UC3[Manage Settings]
        UC4[Log Out]
    end

    subgraph DataExploration["Data Exploration"]
        UC5[Upload CSV / Excel]
        UC6[Preview Dataset]
        UC7[Run Quality & Missing Value Check]
        UC8[Compute Summary Statistics]
        UC9[Generate Visualizations]
        UC10[Export Charts]
    end

    subgraph GuidedLearning["Guided Learning"]
        UC11[Interact with AI Tutor]
        UC12[Select Autonomy Dial Level]
        UC13[Track Learning Progress]
    end

    Student --> UC1
    Student --> UC2
    Student --> UC3
    Student --> UC4
    Student --> UC5
    Student --> UC6
    Student --> UC7
    Student --> UC8
    Student --> UC9
    Student --> UC10
    Student --> UC11
    Student --> UC12
    Student --> UC13
```

---

## 2. Authentication & Session Flow (Sequence Diagram)

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant LoginWindow as Login Window
    participant AuthService as Auth Service
    participant UserRepo as User Repository
    participant SQLite as SQLite DB
    participant Session as User Session
    participant MainWindow as Main Window

    Student->>LoginWindow: Enter Email & Password, click "Sign In"
    LoginWindow->>AuthService: authenticate(email, password)
    AuthService->>UserRepo: get_by_email(email)
    UserRepo->>SQLite: SELECT * FROM users WHERE email = ?
    SQLite-->>UserRepo: user record (salt, hash)
    UserRepo-->>AuthService: User entity
    AuthService->>AuthService: compute PBKDF2(password, salt)
    AuthService->>AuthService: compare_digest(computed, stored_hash)
    alt Credentials Valid
        AuthService->>Session: set_current_user(user)
        AuthService-->>LoginWindow: Success(User)
        LoginWindow->>MainWindow: show()
        LoginWindow->>LoginWindow: close()
        MainWindow->>MainWindow: load_user_settings() & render_dashboard()
    else Credentials Invalid
        AuthService-->>LoginWindow: Failure("Invalid email or password")
        LoginWindow->>Student: Display error banner
    end
```

---

## 3. Autonomy Dial State Transitions (State Diagram)

```mermaid
stateDiagram-v2
    [*] --> Level2_Guided : Default Startup

    Level1_Independent: Level 1 (Independent)
    Level1_Independent: Provides hints, Socratic questions, no direct solutions
    
    Level2_Guided: Level 2 (Guided)
    Level2_Guided: Step-by-step guidance, partial clues, hints

    Level3_Detailed: Level 3 (Detailed)
    Level3_Detailed: Complete explanations, code walkthroughs, examples

    Level1_Independent --> Level2_Guided : Student adjusts dial to 2
    Level1_Independent --> Level3_Detailed : Student adjusts dial to 3
    Level2_Guided --> Level1_Independent : Student adjusts dial to 1
    Level2_Guided --> Level3_Detailed : Student adjusts dial to 3
    Level3_Detailed --> Level1_Independent : Student adjusts dial to 1
    Level3_Detailed --> Level2_Guided : Student adjusts dial to 2
```
