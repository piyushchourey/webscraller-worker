
import os
import uuid
import datetime
import json
import logging
from typing import List, Optional
from urllib.parse import urlparse, parse_qs

# Optional FastAPI imports (only required if you expose this module through a FastAPI app)
try:  # pragma: no cover
    from fastapi import HTTPException, UploadFile, File, Form
except Exception:  # pragma: no cover
    HTTPException = Exception  # type: ignore
    UploadFile = object  # type: ignore

    def File(*args, **kwargs):  # type: ignore
        return None

    def Form(*args, **kwargs):  # type: ignore
        return None

# Optional dependencies for extraction/vectorization (loaded when available)
try:
    from PyPDF2 import PdfReader
except Exception:  # pragma: no cover
    PdfReader = None  # type: ignore

try:
    import docx
except Exception:  # pragma: no cover
    docx = None  # type: ignore

try:
    import openpyxl
except Exception:  # pragma: no cover
    openpyxl = None  # type: ignore

try:
    import xlrd
except Exception:  # pragma: no cover
    xlrd = None  # type: ignore

try:
    from pptx import Presentation
except Exception:  # pragma: no cover
    Presentation = None  # type: ignore

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except Exception:  # pragma: no cover
    YouTubeTranscriptApi = None  # type: ignore

try:
    from faster_whisper import WhisperModel
except Exception:  # pragma: no cover
    WhisperModel = None  # type: ignore

try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_community.vectorstores import FAISS
    from langchain.docstore.document import Document
except Exception:  # pragma: no cover
    RecursiveCharacterTextSplitter = None  # type: ignore
    FAISS = None  # type: ignore
    Document = None  # type: ignore

try:
    from config import Modal_Config
except Exception:  # pragma: no cover
    Modal_Config = None  # type: ignore

modal_config = Modal_Config() if Modal_Config else None


ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__)))  # Go up to AIChatBot/new_LLM_Server folder
PROJECT_DIR = os.path.abspath(os.path.join(ROOT_DIR, ".."))  # Go up to AIChatBot folder
VECTOR_STORE_DIR = os.path.join(PROJECT_DIR, "vector_stores")
REGISTRY_PATH = os.path.join(VECTOR_STORE_DIR, "registry.json")
UPLOAD_DIR = os.path.join(PROJECT_DIR, "uploads")
os.makedirs(VECTOR_STORE_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

def extract_text_from_files(files):
    text = ""
    for file_path in files:
        ext = os.path.splitext(file_path)[1].lower()
        try:
            if ext == '.pdf':
                text += extract_text_from_pdf(file_path)
            elif ext in ['.doc', '.docx']:
                text += extract_text_from_word(file_path)
            elif ext in ['.xls', '.xlsx', '.xlsm', '.xltm']:
                text += extract_text_from_excel(file_path)
            elif ext in ['.ppt', '.pptx']:
                text += extract_text_from_ppt(file_path)
            elif ext in [
                '.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg',
                '.mp4', '.mkv', '.mov', '.avi', '.webm', '.wmv', '.flv', '.ogv'
            ]:
                text += transcribe_with_whisper(file_path, model_size="medium")
        except Exception as e:
            logging.error(f"Error extracting text from {file_path}: {e}")
    return text

def extract_text_from_pdf(file_path):
    text = ""
    try:
        if PdfReader is None:
            logging.error("PyPDF2 not installed; cannot extract PDF text")
            return ""
        pdf_reader = PdfReader(file_path)
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        logging.error(f"Error extracting PDF text: {e}")
    return text

def extract_text_from_word(file_path):
    text = ""
    try:
        if docx is None:
            logging.error("python-docx not installed; cannot extract Word text")
            return ""
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
    except Exception as e:
        logging.error(f"Error extracting Word text: {e}")
    return text

def extract_text_from_excel(file_path):
    text = ""
    try:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.xls':
            if xlrd is None:
                logging.error("xlrd not installed; cannot extract .xls text")
                return ""
            workbook = xlrd.open_workbook(file_path)
            for sheet_name in workbook.sheet_names():
                sheet = workbook.sheet_by_name(sheet_name)
                text += f"Sheet: {sheet_name}\n"
                for row_idx in range(sheet.nrows):
                    row_values = [str(sheet.cell_value(row_idx, col_idx)) for col_idx in range(sheet.ncols) if sheet.cell_value(row_idx, col_idx)]
                    if row_values:
                        text += " | ".join(row_values) + "\n"
                text += "\n"
        else:
            if openpyxl is None:
                logging.error("openpyxl not installed; cannot extract .xlsx text")
                return ""
            workbook = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                text += f"Sheet: {sheet_name}\n"
                for row in sheet.rows:
                    row_values = [str(cell.value) for cell in row if cell.value]
                    if row_values:
                        text += " | ".join(row_values) + "\n"
                text += "\n"
    except Exception as e:
        logging.error(f"Error extracting Excel text: {e}")
    return text


def extract_text_from_youtube(url):
    try:
        if YouTubeTranscriptApi is None:
            raise ValueError("youtube-transcript-api not installed")
        video_id = extract_video_id(url)
        ytt_api = YouTubeTranscriptApi()
        fetched_transcript = ytt_api.fetch(video_id)
        transcript_text = " ".join([item.text for item in fetched_transcript])
        return transcript_text
    except Exception as e:
        raise ValueError(f"Failed to fetch YouTube transcript: {e}")

def extract_video_id(url: str) -> str:
    """
    Extracts YouTube video ID from a URL.
    Supports both long and short formats.
    """
    parsed_url = urlparse(url)
    
    # Case 1: Standard YouTube URL (https://www.youtube.com/watch?v=VIDEO_ID)
    if parsed_url.hostname in ["www.youtube.com", "youtube.com"]:
        if parsed_url.path == "/watch":
            return parse_qs(parsed_url.query)["v"][0]
        elif parsed_url.path.startswith("/embed/"):
            return parsed_url.path.split("/")[2]
        elif parsed_url.path.startswith("/v/"):
            return parsed_url.path.split("/")[2]
    
    # Case 2: Shortened YouTube URL (https://youtu.be/VIDEO_ID)
    if parsed_url.hostname == "youtu.be":
        return parsed_url.path[1:]
    
    raise ValueError("Invalid YouTube URL format")



# def extract_text_from_ppt(file_path):
#     ppt_loader = UnstructuredPowerPointLoader(file_path, mode="elements")
#     docs = ppt_loader.load()
#     print(len(docs))
#     print(docs)


def extract_text_from_ppt(file_path):
    text = ""
    try:
        if Presentation is None:
            logging.error("python-pptx not installed; cannot extract PPT text")
            return ""
        prs = Presentation(file_path)
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text += shape.text + "\n"
    except Exception as e:
        logging.error(f"Error extracting PPT text: {e}")
    return text
 

def get_text_chunks(text, chunk_size=1000, chunk_overlap=100):
    if RecursiveCharacterTextSplitter is None:
        raise RuntimeError("langchain not installed; cannot split text into chunks")
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return splitter.split_text(text)

def save_vector_stores_registry(registry):
    with open(REGISTRY_PATH, 'w') as f:
        json.dump(registry, f, indent=2)

def load_vector_stores_registry():
    if os.path.exists(REGISTRY_PATH):
        with open(REGISTRY_PATH, 'r') as f:
            return json.load(f)
    return []

def create_vector_store_from_text(
    text: str,
    *,
    store_name: Optional[str] = None,
    description: Optional[str] = None,
    source: Optional[str] = None,
    source_type: str = "text",
    extra_metadata: Optional[dict] = None,
    chunk_size: int = 1000,
    chunk_overlap: int = 100,
):
    """
    Create a FAISS vector store from a plain text string.
    This is useful for scraping pipelines where you already have cleaned text and
    want to vectorize without uploading a file.
    """
    if not text or not str(text).strip():
        raise ValueError("No text provided for vector store creation")

    store_id = str(uuid.uuid4())
    vector_store = None

    try:
        # Split into chunks
        chunks = get_text_chunks(str(text), chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        if not chunks:
            raise ValueError("No text chunks created")

        if FAISS is None or Document is None:
            raise RuntimeError("langchain-community not installed; cannot create FAISS vector store")
        if modal_config is None:
            raise RuntimeError("Modal_Config not available; cannot resolve embeddings")

        embeddings = modal_config.ollama_embeddings
        vector_store_path = os.path.join(VECTOR_STORE_DIR, f"faiss_index_{store_id}")

        total_chunks = len(chunks)
        logging.info(f"Starting incremental embedding for {total_chunks} text chunks")

        created_at = datetime.datetime.now().isoformat()
        meta_base = {
            "store_id": store_id,
            "store_name": store_name or f"Vector Store {store_id}",
            "description": description or store_name or "No description available",
            "source": source or (store_name or "text"),
            "created_at": created_at,
            "source_type": source_type,
        }
        if extra_metadata:
            meta_base.update(extra_metadata)

        for idx, chunk in enumerate(chunks):
            document = Document(
                page_content=chunk,
                metadata={**meta_base, "chunk_index": idx},
            )

            if vector_store is None:
                vector_store = FAISS.from_documents([document], embedding=embeddings)
                logging.info(f"Created vector store with chunk 1/{total_chunks}")
            else:
                vector_store.add_documents([document])
                if (idx + 1) % 10 == 0 or idx == total_chunks - 1:
                    logging.info(f"Processed chunk {idx + 1}/{total_chunks}")

            if (idx + 1) % 50 == 0:
                vector_store.save_local(vector_store_path)
                logging.info(f"Saved intermediate state at chunk {idx + 1}")

        vector_store.save_local(vector_store_path)
        logging.info(f"Vector store creation completed with {total_chunks} chunks")

        # Update registry
        registry = load_vector_stores_registry()
        new_store = {
            "id": store_id,
            "name": store_name or f"Vector Store {store_id}",
            "description": description or store_name or "No description available",
            "path": f"vector_stores/faiss_index_{store_id}",
            "created_at": created_at,
            "created_by": "Admin",
            "chunk_count": len(chunks),
            "metadata_enabled": True,
            "knowledge_base_activated": False,
            "source_type": source_type,
            "source": source,
        }
        registry.append(new_store)
        save_vector_stores_registry(registry)

        return new_store

    finally:
        vector_store = None
        import gc
        gc.collect()


def create_vector_store_from_file_bytes(
    file_bytes: bytes,
    *,
    filename: str,
    store_name: Optional[str] = None,
    description: Optional[str] = None,
):
    """Direct-call helper: save bytes to uploads/ then reuse existing extraction + vectorization."""
    if not file_bytes:
        raise ValueError("Empty file_bytes")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(UPLOAD_DIR, filename)
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    text = extract_text_from_files([file_path])
    return create_vector_store_from_text(
        text,
        store_name=store_name,
        description=description,
        source=filename,
        source_type="document",
        extra_metadata={"file_name": filename, "file_path": file_path},
    )


def create_vector_store_from_youtube_url(
    youtube_url: str,
    *,
    store_name: Optional[str] = None,
    description: Optional[str] = None,
):
    """Direct-call helper: fetch transcript then vectorize."""
    text = extract_text_from_youtube(youtube_url)
    return create_vector_store_from_text(
        text,
        store_name=store_name,
        description=description,
        source=youtube_url,
        source_type="youtube",
        extra_metadata={"youtube_url": youtube_url},
    )


def transcribe_with_whisper(file_path, model_size="medium"):
    """
    Transcribe audio/video using faster-whisper.
    Handles both audio (.mp3, .wav, etc.) and video (.mp4, .mkv, etc.) directly.
    """
    try:
        if WhisperModel is None:
            logging.error("faster-whisper not installed; cannot transcribe media")
            return ""
        model = WhisperModel(model_size, device="cpu")  # or "cuda" if GPU
        segments, _ = model.transcribe(file_path)
        transcript = " ".join([segment.text for segment in segments])
        return transcript
    except Exception as e:
        logging.error(f"Error transcribing {file_path}: {e}")
        return ""


# FastAPI endpoint functions (to be imported in agent.py)
async def create_vector_store_endpoint(
    files: List[UploadFile] = File(...),
    store_name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    llm_token: str = Form(...)
):
    """FastAPI endpoint for creating vector store from files with incremental indexed flow"""
    # Verify token
    if not llm_token:
        raise HTTPException(status_code=401, detail="Missing llm_token")
    
    store_id = str(uuid.uuid4())
    upload_paths = []
    vector_store = None
    
    try:
        for file in files:
            file_path = os.path.join(UPLOAD_DIR, file.filename)
            # Determine source type from extension
            ext = os.path.splitext(file_path)[1].lower()
            if ext in ['.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg']:
                source_type = "audio"
            elif ext in ['.mp4', '.mkv', '.mov', '.avi', '.webm', '.wmv', '.flv', '.ogv']:
                source_type = "video"
            else:
                source_type = "document"
            
            # Save uploaded file
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            upload_paths.append(file_path)

        # Extract text
        text = extract_text_from_files(upload_paths)
        
        if not text.strip():
            raise HTTPException(status_code=400, detail='No readable text found in uploaded files')
        
        # Split into chunks
        chunks = get_text_chunks(text)
        if not chunks:
            raise HTTPException(status_code=400, detail='No text chunks created')
        
        # Initialize embeddings
        embeddings = modal_config.ollama_embeddings
        vector_store_path = os.path.join(VECTOR_STORE_DIR, f"faiss_index_{store_id}")
        
        # Process chunks one by one with indexed incremental approach
        total_chunks = len(chunks)
        logging.info(f"Starting incremental embedding for {total_chunks} chunks")
        
        for idx, chunk in enumerate(chunks):
            # Create single document with metadata
            document = Document(
                page_content=chunk,
                metadata={
                    "store_id": store_id,
                    "store_name": store_name or f"Vector Store {store_id}",
                    "description": description or store_name or "No description available",
                    "source": store_name if store_name else file.filename,
                    "created_at": datetime.datetime.now().isoformat(),
                    "chunk_index": idx,
                    "file_name": file.filename,
                    "file_path": file_path,
                    "source_type": source_type
                }
            )
            
            # Incremental addition
            if vector_store is None:
                # First chunk: create new vector store
                vector_store = FAISS.from_documents([document], embedding=embeddings)
                logging.info(f"Created vector store with chunk 1/{total_chunks}")
                print(f"Created vector store with chunk 1/{total_chunks}")
            else:
                # Add document incrementally using add_documents
                vector_store.add_documents([document])
                
                # Log progress every 10 chunks or at the end
                if (idx + 1) % 10 == 0 or idx == total_chunks - 1:
                    logging.info(f"Processed chunk {idx + 1}/{total_chunks}")
                    print(f"Processed chunk {idx + 1}/{total_chunks}")
            
            # Save intermediate state every 50 chunks to prevent data loss
            if (idx + 1) % 50 == 0:
                vector_store.save_local(vector_store_path)
                logging.info(f"Saved intermediate state at chunk {idx + 1}")
                print(f"Saved intermediate state at chunk {idx + 1}")
        
        # Final save
        vector_store.save_local(vector_store_path)
        logging.info(f"Vector store creation completed with {total_chunks} chunks")
        print(f"Vector store creation completed with {total_chunks} chunks")
        print(f"Vector store saved at {vector_store_path} and total Tokens used: {total_chunks * 1000 // 4}")

        # Update registry
        registry = load_vector_stores_registry()
        created_at = datetime.datetime.now().isoformat()
        new_store = {
            'id': store_id,
            'name': store_name or f"Vector Store {store_id}",
            'description': description or store_name or "No description available",
            'path': f'vector_stores/faiss_index_{store_id}',
            'created_at': created_at,
            'created_by': 'Admin',
            'chunk_count': len(chunks),
            'file_name': file.filename,
            'file_path': file_path,
            'metadata_enabled': True,
            'knowledge_base_activated': False,
            'source_type': source_type
        }
        registry.append(new_store)
        save_vector_stores_registry(registry)

        return new_store

    except Exception as e:
        logging.error(f"Error creating vector store: {e}")
        raise HTTPException(status_code=500, detail=f'Error creating vector store: {str(e)}')
    finally:
        # Clean up memory
        vector_store = None
        import gc
        gc.collect()


async def create_vector_store_youtube_endpoint(request_data: dict):
    """FastAPI endpoint for creating vector store from YouTube with incremental indexed flow"""
    # Verify token
    llm_token = request_data.get("llm_token")
    if not llm_token:
        raise HTTPException(status_code=401, detail="Missing llm_token")
    
    youtube_url = request_data.get('youtube_url')
    store_name = request_data.get('store_name')
    description = request_data.get('description')
    user_id = request_data.get('user_id')
    
    if not youtube_url:
        raise HTTPException(status_code=400, detail='YouTube URL is required')

    store_id = str(uuid.uuid4())
    vector_store = None

    try:
        # Extract text from YouTube transcript
        text = extract_text_from_youtube(youtube_url)
        if not text.strip():
            raise HTTPException(status_code=400, detail='No transcript found for the provided YouTube URL')
        
        # Split into chunks
        chunks = get_text_chunks(text)
        if not chunks:
            raise HTTPException(status_code=400, detail='No text chunks created')

        # Initialize embeddings
        embeddings = modal_config.ollama_embeddings
        vector_store_path = os.path.join(VECTOR_STORE_DIR, f"faiss_index_{store_id}")
        
        # Process chunks one by one with indexed incremental approach
        total_chunks = len(chunks)
        logging.info(f"Starting incremental embedding for {total_chunks} YouTube chunks")
        
        for idx, chunk in enumerate(chunks):
            document = Document(
                page_content=chunk,
                metadata={
                    "store_id": store_id,
                    "store_name": store_name or f"Vector Store {store_id}",
                    "description": description or store_name or "No description available",
                    "source": store_name if store_name else youtube_url,
                    "created_at": datetime.datetime.now().isoformat(),
                    "chunk_index": idx,
                    "youtube_url": youtube_url,
                    "source_type": "youtube"
                }
            )


            if vector_store is None:
                vector_store = FAISS.from_documents([document], embedding=embeddings)
                logging.info(f"Created vector store with chunk 1/{total_chunks}")
                print(f"Created youtube video vector store with chunk 1/{total_chunks}")
            else:
                vector_store.add_documents([document])
                
                if (idx + 1) % 10 == 0 or idx == total_chunks - 1:
                    logging.info(f"Processed chunk {idx + 1}/{total_chunks}")
                    print(f"Processed youtube video chunk {idx + 1}/{total_chunks}")
            
            # Save intermediate state every 50 chunks
            if (idx + 1) % 50 == 0:
                vector_store.save_local(vector_store_path)
                logging.info(f"Saved intermediate state at chunk {idx + 1}")
                print(f"Saved intermediate state at youtube video chunk {idx + 1}")
        
        # Final save
        vector_store.save_local(vector_store_path)
        logging.info(f"Vector store creation completed with {total_chunks} chunks")
        print(f"Vector store creation completed with {total_chunks} chunks")

        # Update registry
        registry = load_vector_stores_registry()
        created_at = datetime.datetime.now().isoformat()
        new_store = {
            'id': store_id,
            'name': store_name or f"Vector Store {store_id}",
            "description": description or store_name or "No description available",
            'path': f'vector_stores/faiss_index_{store_id}',
            'created_at': created_at,
            'created_by': 'Admin',
            'chunk_count': len(chunks),
            'youtube_url': youtube_url,
            'metadata_enabled': True,
            'knowledge_base_activated': False,
            'source_type': 'youtube'
        }
        registry.append(new_store)
        save_vector_stores_registry(registry)

        return new_store

    except Exception as e:
        logging.error(f"Error creating vector store: {e}")
        raise HTTPException(status_code=500, detail=f'Error creating vector store: {str(e)}')
    finally:
        vector_store = None
        import gc
        gc.collect()


async def create_vector_store_text_endpoint(request_data: dict):
    """FastAPI endpoint for creating vector store from plain text (scraped/cleaned)."""
    llm_token = request_data.get("llm_token")
    if not llm_token:
        raise HTTPException(status_code=401, detail="Missing llm_token")

    text = request_data.get("text")
    if not text or not str(text).strip():
        raise HTTPException(status_code=400, detail="text is required")

    store_name = request_data.get("store_name")
    description = request_data.get("description")
    source = request_data.get("source")
    source_type = request_data.get("source_type") or "text"

    try:
        return create_vector_store_from_text(
            text,
            store_name=store_name,
            description=description,
            source=source,
            source_type=source_type,
            extra_metadata={"source_url": request_data.get("source_url")} if request_data.get("source_url") else None,
        )
    except Exception as e:
        logging.error(f"Error creating vector store from text: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating vector store: {str(e)}")