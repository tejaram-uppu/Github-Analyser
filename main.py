
import requests
import base64
from urllib.parse import urlparse, quote

import numpy as np
import faiss

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from google import genai

import os
from dotenv import load_dotenv

load_dotenv()

# ==================================================
# 1. CONFIGURATION
# ==================================================

# Paste your Gemini API key directly here

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


GEMINI_MODEL = "gemini-3.5-flash-lite"

GITHUB_HEADERS = {
    "Accept": "application/vnd.github+json"
}

# Load embedding model once when Flask starts
model = SentenceTransformer(
    "sentence-transformers/all-mpnet-base-v2"
)

# Gemini client is created when the first question is asked
gemini_client = None

# ==================================================
# 2. REPOSITORY STATE
# ==================================================

repository_state = {
    "metadata": None,
    "files": [],
    "contents": {},
    "chunks": [],
    "index": None
}

chat_history = []

# ==================================================
# 3. GITHUB URL PROCESSING
# ==================================================

def parse_github_url(repo_url):

    parsed_url = urlparse(repo_url.strip())

    if parsed_url.netloc.lower() not in (
        "github.com",
        "www.github.com"
    ):
        raise ValueError("Please enter a valid GitHub URL.")

    parts = parsed_url.path.strip("/").split("/")

    if len(parts) < 2:
        raise ValueError("Invalid GitHub repository URL.")

    owner = parts[0]
    repo = parts[1]

    if repo.endswith(".git"):
        repo = repo[:-4]

    return owner, repo

# ==================================================
# 4. PROCESS REPOSITORY
# ==================================================

def process_repository(repo_url):

    global chat_history

    owner, repo = parse_github_url(repo_url)

    api_url = (
        f"https://api.github.com/repos/{owner}/{repo}"
    )

    # --------------------------------------------------
    # Fetch repository details
    # --------------------------------------------------

    response = requests.get(
        api_url,
        headers=GITHUB_HEADERS,
        timeout=30
    )

    print("GitHub Status:", response.status_code)

    if response.status_code != 200:
        raise Exception(
            f"Failed to fetch repository details. "
            f"GitHub status: {response.status_code}"
        )

    data = response.json()

    print("\n--- Repository Details ---")
    print("Name:", data.get("name"))
    print("Owner:", data.get("owner", {}).get("login"))
    print("Description:", data.get("description"))
    print("Language:", data.get("language"))
    print("Stars:", data.get("stargazers_count"))
    print("Forks:", data.get("forks_count"))
    print("Default Branch:", data.get("default_branch"))

    branch = data["default_branch"]

    # --------------------------------------------------
    # Fetch repository file tree
    # --------------------------------------------------

    tree_url = (
        api_url
        + "/git/trees/"
        + quote(branch, safe="")
        + "?recursive=1"
    )

    tree_response = requests.get(
        tree_url,
        headers=GITHUB_HEADERS,
        timeout=30
    )

    if tree_response.status_code != 200:
        raise Exception(
            f"Failed to fetch repository tree. "
            f"GitHub status: {tree_response.status_code}"
        )

    tree_data = tree_response.json()

    if tree_data.get("truncated"):
        raise Exception(
            "GitHub returned an incomplete file tree. "
            "This repository is too large for this version."
        )

    # --------------------------------------------------
    # Identify supported files
    # --------------------------------------------------

    repository_files = []

    supported_extensions = (
        ".py", ".js", ".jsx", ".ts", ".tsx",
        ".java", ".cpp", ".c", ".go",
        ".html", ".css", ".md", ".json",
        ".txt", ".yaml", ".yml", ".xml",
        ".sql", ".sh", ".toml"
    )

    for item in tree_data.get("tree", []):

        if item.get("type") != "blob":
            continue

        file_path = item["path"]

        print("FILE:", file_path)

        # Never fetch environment secret files
        if file_path == ".env" or file_path.startswith(".env."):
            continue

        # Ignore files larger than 1 MB
        if item.get("size", 0) > 1_000_000:
            continue

        if (
            file_path.endswith(supported_extensions)
            or file_path in ("requirements.txt", "Dockerfile")
        ):
            repository_files.append(file_path)

    print("\nTotal files found:", len(repository_files))

    # --------------------------------------------------
    # Download file contents
    # --------------------------------------------------

    repository_contents = {}

    for file_path in repository_files:

        encoded_path = quote(file_path, safe="/")

        file_url = (
            api_url
            + "/contents/"
            + encoded_path
            + "?ref="
            + quote(branch, safe="")
        )

        file_response = requests.get(
            file_url,
            headers=GITHUB_HEADERS,
            timeout=30
        )

        if file_response.status_code == 200:

            file_data = file_response.json()

            if file_data.get("encoding") == "base64":

                encoded_content = file_data["content"]

                decoded_content = base64.b64decode(
                    encoded_content
                ).decode("utf-8", errors="replace")

                if decoded_content.strip():
                    repository_contents[file_path] = decoded_content

                    print("Fetched:", file_path)

            else:
                print("Skipped:", file_path)

        else:
            print("Failed:", file_path)

    print(
        "\nTotal files downloaded:",
        len(repository_contents)
    )

    if not repository_contents:
        raise Exception("No supported file contents were downloaded.")

    # --------------------------------------------------
    # Split file contents into chunks
    # --------------------------------------------------

    all_chunks = []

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    for file_path, content in repository_contents.items():

        chunks = text_splitter.split_text(content)

        for chunk in chunks:

            all_chunks.append({
                "file_name": file_path,
                "content": chunk
            })

    print("\nTotal chunks created:", len(all_chunks))

    if not all_chunks:
        raise Exception("No chunks were created from the repository.")

    # --------------------------------------------------
    # Generate embeddings
    # --------------------------------------------------

    texts = [
        chunk["content"]
        for chunk in all_chunks
    ]

    embeddings = model.encode(
        texts,
        convert_to_numpy=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype="float32"
    )

    print("Embeddings shape:", embeddings.shape)

    # --------------------------------------------------
    # Create FAISS index
    # --------------------------------------------------

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatL2(dimension)

    index.add(embeddings)

    print("Total vectors stored:", index.ntotal)

    # --------------------------------------------------
    # Store repository data
    # --------------------------------------------------

    repository_state["metadata"] = data
    repository_state["files"] = list(repository_contents.keys())
    repository_state["contents"] = repository_contents
    repository_state["chunks"] = all_chunks
    repository_state["index"] = index

    # Clear previous repository conversation
    chat_history = []

    print("\nRepository processed successfully.")

    return {
        "metadata": data,
        "files": list(repository_contents.keys())
    }

# ==================================================
# 5. GET INDIVIDUAL FILE CONTENT
# ==================================================

def get_file_content(file_path):

    if not repository_state["contents"]:
        raise Exception("Please analyze a repository first.")

    if file_path not in repository_state["contents"]:
        raise Exception("File not found.")

    return repository_state["contents"][file_path]

# ==================================================
# 6. GEMINI CLIENT
# ==================================================

def get_gemini_client():

    global gemini_client

    if (
        not GEMINI_API_KEY
        or GEMINI_API_KEY == "PASTE_YOUR_GEMINI_API_KEY_HERE"
    ):
        raise ValueError(
            "Please add your Gemini API key in main.py."
        )

    if gemini_client is None:

        gemini_client = genai.Client(
            api_key=GEMINI_API_KEY
        )

    return gemini_client

# ==================================================
# 7. ANSWER QUESTIONS USING RAG
# ==================================================

def answer_question(question, selected_file=None):

    global chat_history

    if repository_state["index"] is None:
        raise Exception("Please analyze a repository first.")

    if not question or not question.strip():
        raise ValueError("Please enter a question.")

    # --------------------------------------------------
    # Convert question into an embedding
    # --------------------------------------------------

    question_embedding = model.encode(
        [question],
        convert_to_numpy=True
    )

    question_embedding = np.asarray(
        question_embedding,
        dtype="float32"
    )

    # --------------------------------------------------
    # Retrieve relevant chunks from FAISS
    # --------------------------------------------------

    total_chunks = len(repository_state["chunks"])

    k = min(3, total_chunks)

    distances, indices = repository_state["index"].search(
        question_embedding,
        k
    )

    retrieved_chunks = []

    for i in indices[0]:

        if i != -1:

            result = repository_state["chunks"][i]

            retrieved_chunks.append(result)

    # --------------------------------------------------
    # Combine retrieved chunks into context
    # --------------------------------------------------

    context = "\n\n".join(
        f"File: {chunk['file_name']}\n"
        f"Code:\n{chunk['content']}"
        for chunk in retrieved_chunks
    )

    # --------------------------------------------------
    # Add selected file content when available
    # --------------------------------------------------

    selected_file_context = ""

    if selected_file:

        file_content = repository_state["contents"].get(
            selected_file
        )

        if file_content:

            selected_file_context = (
                f"\n\nSelected File: {selected_file}\n"
                f"{file_content[:12000]}"
            )

    # --------------------------------------------------
    # Include recent conversation history
    # --------------------------------------------------

    previous_conversation = ""

    for message in chat_history[-6:]:

        previous_conversation += (
            f"{message['role']}: "
            f"{message['content']}\n"
        )

    # --------------------------------------------------
    # Prepare Gemini prompt
    # --------------------------------------------------

    prompt = f"""
You are a GitHub Repository Explainer.

Answer the user's question using the repository code
provided below.

Instructions:

1. Explain code in beginner-friendly language.
2. Mention file names when relevant.
3. Use the repository context to answer.
4. If the available code does not contain enough information,
   clearly mention that.
5. Do not invent files, functions, or code.
6. Consider the previous conversation when answering follow-up questions.

Previous Conversation:
{previous_conversation}

Repository Context:
{context}

Selected File Context:
{selected_file_context}

User Question:
{question}

Answer:
"""

    # --------------------------------------------------
    # Generate answer using Gemini
    # --------------------------------------------------

    client = get_gemini_client()

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    answer = response.text

    if not answer:
        answer = "I could not generate an answer. Please try again."

    # --------------------------------------------------
    # Update chat history
    # --------------------------------------------------

    chat_history.append({
        "role": "user",
        "content": question
    })

    chat_history.append({
        "role": "assistant",
        "content": answer
    })

    return answer