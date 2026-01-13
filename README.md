# Call Transcript Analyzer API

A FastAPI application that analyzes call transcripts from PDF, Word, or Excel files and generates detailed system prompts for conversational AI bots using Google's Gemini AI.

## Features

- **Multiple File Format Support**: Accepts PDF documents, Word documents (.docx), and Excel files (.xlsx, .xls, .csv)
- **Single & Multiple File Upload**: Upload one file or multiple files for comprehensive analysis
- **Web Interface**: Beautiful HTML interface with drag-and-drop functionality for single or multiple files
- **AI-Powered Analysis**: Uses Google Gemini 2.0-flash to analyze conversation patterns and extract insights
- **Comprehensive System Prompt Generation**: Creates detailed system prompts tailored to conversation flows
- **Multi-language Support**: Handles multilingual conversations and code-switching patterns
- **Custom Prompt Creation**: Generate prompts based on specific company requirements
- **Copy-to-Clipboard**: Easy copying of generated system prompts

## Project Structure

```
├── main.py                 # Main FastAPI application
├── templates/
│   └── index.html         # Web interface
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .env                  # Your environment variables (create from .env.example)
└── README.md             # This file
```

## Installation

1. Clone the repository and navigate to the project directory

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your Gemini API key
```

4. Get a Gemini API key from [Google AI Studio](https://makersuite.google.com/app/apikey)

## Usage

### Start the server:
```bash
python main.py
```

The application will be available at `http://localhost:8000`

### Web Interface
- **Home Page**: `http://localhost:8000` - Upload files and generate system prompts
- **API Documentation**: `http://localhost:8000/docs` - Interactive API documentation

### Using the Web Interface

1. **Open your browser** and go to `http://localhost:8000`
2. **Upload files** by dragging and dropping or clicking "Choose Files"
   - **Single file**: Upload one transcript for focused analysis
   - **Multiple files**: Upload several transcripts for comprehensive analysis across all conversations
3. **Supported formats**: PDF, Word (.docx), Excel (.xlsx, .xls), CSV
4. **Click "Analyze"** to process the transcript(s)
5. **Review results** including the generated system prompt
6. **Copy the prompt** using the copy button

## File Format Support

### PDF Files
- Extracts text from all pages
- Handles multi-page documents
- Preserves conversation structure

### Word Documents (.docx)
- Extracts text from paragraphs
- Processes tables and structured content
- Maintains formatting context

### Excel/CSV Files
- Processes all text columns
- Combines multiple columns into analysis
- Supports .xlsx, .xls, and .csv formats

## API Endpoints

### 1. Web Interface
**GET** `/`

Serves the HTML interface for file upload and analysis.

### 2. Single File Upload & Analysis
**POST** `/upload-transcript`

Upload a single PDF, Word, or Excel file containing call transcripts for analysis.

**Parameters:**
- `file`: Upload file (PDF, Word, Excel, or CSV)

**Response:**
```json
{
  "status": "success",
  "filename": "transcript.docx",
  "analysis": {
    "system_prompt": "...",
    "transcript_length": 5000,
    "analysis_timestamp": "2024-01-13T10:30:00",
    "prompt_length": 8000
  }
}
```

### 3. Multiple Files Upload & Analysis
**POST** `/upload-multiple-transcripts`

Upload multiple files containing call transcripts for comprehensive analysis.

**Parameters:**
- `files`: Multiple upload files (PDF, Word, Excel, or CSV)

**Response:**
```json
{
  "status": "success",
  "total_files": 3,
  "processed_files": [
    {"filename": "transcript1.docx", "content_length": 2000, "status": "processed"},
    {"filename": "transcript2.pdf", "content_length": 1500, "status": "processed"}
  ],
  "analysis": {
    "system_prompt": "...",
    "total_transcript_length": 8000,
    "files_processed": 2,
    "analysis_timestamp": "2024-01-13T10:30:00",
    "prompt_length": 12000
  }
}
```

### 4. Generate Custom Prompt
**POST** `/generate-custom-prompt`

Generate a system prompt based on specific requirements.

**Request Body:**
```json
{
  "company_name": "L&T Finance",
  "use_case": "Customer survey calls",
  "language_preferences": ["Hindi", "English", "Hinglish"],
  "additional_context": "Focus on payment experience feedback"
}
```

### 5. Health Check
**GET** `/health`

Check API health status.

## Testing

### Quick Test:
1. Start the server: `python main.py`
2. Open your browser and go to `http://localhost:8000`
3. Upload call transcript files (single or multiple)
4. Click "Analyze Single File" or "Analyze Multiple Files"
5. Review and copy the generated system prompt

### API Testing:
- Visit `http://localhost:8000/docs` for interactive API documentation
- Use the `/upload-transcript` endpoint to test single file uploads
- Use the `/upload-multiple-transcripts` endpoint to test multiple file uploads
- Use the `/generate-custom-prompt` endpoint for custom requirements

## Example System Prompt Output

The API generates comprehensive system prompts similar to the L&T Finance example, including:

- **Role Definition**: Clear AI assistant identity and purpose
- **Conversation Flow**: Step-by-step interaction management
- **Response Classification**: Detailed categories (YES, NO, UNCLEAR, etc.)
- **Action Mapping**: Specific actions for each response type
- **Language Handling**: Multi-language and code-switching support
- **Error Handling**: Graceful handling of edge cases
- **JSON Response Format**: Structured output specifications

## Environment Variables

- `GEMINI_API_KEY`: Required - Your Google Gemini API key

## Error Handling

The API includes comprehensive error handling for:
- Invalid file formats
- API key issues
- File processing errors
- Gemini API failures
- Network connectivity issues

## Development

To run in development mode with auto-reload:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Web Interface Features

- **Drag & Drop**: Easy file upload with drag and drop support
- **File Validation**: Automatic file type and size validation
- **Progress Indicators**: Loading animations during analysis
- **Responsive Design**: Works on desktop and mobile devices
- **Copy to Clipboard**: One-click copying of generated prompts
- **Error Handling**: User-friendly error messages and recovery# prompt
