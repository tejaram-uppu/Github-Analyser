# GitHub Repository Explainer

An AI-powered application that helps developers understand GitHub repositories using Retrieval-Augmented Generation (RAG).

## Features
- Analyze public GitHub repositories.
- Explore repository files.
- View source code.
- Ask questions about repository code.
- Retrieve relevant code chunks using FAISS.
- Generate AI-powered answers using Gemini.

## Tech Stack
- Python
- Flask
- GitHub API
- Sentence Transformers
- FAISS
- Google Gemini API
- HTML, CSS, JavaScript

## How It Works

The application follows a Retrieval-Augmented Generation (RAG) workflow.

### Step 1: Repository Input
The user enters a public GitHub repository URL through the web interface.

### Step 2: GitHub API Integration
The Flask backend uses Python Requests to communicate with the GitHub REST API.

It retrieves:
- Repository metadata.
- Default branch information.
- Repository file structure.
- Supported source file contents.

### Step 3: Text Extraction and Chunking
The retrieved source code is processed using LangChain's RecursiveCharacterTextSplitter.

The code is divided into smaller chunks:
- Chunk size: 500 characters.
- Chunk overlap: 50 characters.

This helps preserve context between neighboring code sections.

### Step 4: Embedding Generation
Sentence Transformers converts each code chunk into numerical vector embeddings using:

`sentence-transformers/all-mpnet-base-v2`

These embeddings represent the semantic meaning of the code.

### Step 5: Vector Storage
FAISS (Facebook AI Similarity Search) stores the generated embeddings in an in-memory vector index.

The application uses an IndexFlatL2 index for similarity-based retrieval.

### Step 6: Question Processing and Retrieval
When a user asks a question:
1. The question is converted into an embedding.
2. FAISS searches for the most relevant code chunks.
3. The top matching chunks are retrieved.
4. The retrieved code is combined into contextual information.

### Step 7: AI Response Generation
The retrieved context and recent conversation history are passed to Google Gemini.

Gemini generates an answer based on the available repository context.

### Step 8: Display Results
The generated answer is returned through Flask and displayed in the web interface.

## Architecture

User
  |
  v
Frontend (HTML, CSS, JavaScript)
  |
  v
Flask Backend (app.py)
  |
  v
RAG Pipeline (main.py)
  |
  +---- GitHub REST API
  |
  +---- Text Chunking
  |
  +---- Sentence Transformers
  |
  +---- FAISS Vector Search
  |
  +---- Google Gemini API
  |
  v
Contextual AI Response
  |
  v
Frontend Chat Interface


### File Responsibilities

- `app.py`: Flask application and API routes.
- `main.py`: GitHub integration, code processing, embeddings, FAISS retrieval, and Gemini response generation.
- `templates/final.html`: Frontend user interface.
- `.env`: Stores the Gemini API key locally.
- `requirements.txt`: Python project dependencies.
- `.gitignore`: Prevents sensitive and unnecessary files from being committed.

## Installation and Setup

### Prerequisites
- Python 3.11
- Git
- GitHub account
- Google Gemini API key

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/github-repo-explainer.git
cd github-repo-explainer
```

### Step 2: Create a Virtual Environment

```bash
python -m venv env
```

Activate it on Windows:

```powershell
env\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure API Key

Create a `.env` file in the project root directory.

Add:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never upload your `.env` file to GitHub.

### Step 5: Run the Application

```bash
python app.py
```

Open your browser:

http://127.0.0.1:5001

## How to Use

1. Open the application in your browser.
2. Enter a public GitHub repository URL.
3. Click **Analyze Repository**.
4. Wait for repository processing to complete.
5. Browse the available repository files.
6. Select a file to view its source code.
7. Ask questions using the AI chat assistant.
8. Explore the generated explanations based on relevant repository code.

### Example Questions

- What is the purpose of this repository?
- Explain the main.py file.
- How does authentication work in this project?
- Where is the API integration implemented?
- Explain the overall application architecture.
- Which file handles user input?

## Limitations

- Currently supports public GitHub repositories.
- Repository processing depends on GitHub API availability and network connectivity.
- Large repositories may require more processing time and memory.
- Only supported file types are processed.
- AI responses depend on the retrieved code context and may occasionally be inaccurate.
- Repository embeddings and chat history are maintained in application memory and are not permanently stored.

## Future Enhancements

- Support for private GitHub repositories.
- Persistent conversation history.
- Database integration.
- Improved retrieval strategies.
- Support for larger repositories.
- Deployment as a publicly accessible web application.

## Security

- Gemini API keys are stored in environment variables.
- `.env` is excluded through `.gitignore`.
- Never commit API keys, passwords, or other credentials.

## Author

**Teja Ram Uppu**

GitHub: https://github.com/tejaram-uppu

LinkedIn: https://www.linkedin.com/in/tejaram-uppu/

Instagram: tejaramuppu
## Security
Never upload your `.env` file or expose your API key.
