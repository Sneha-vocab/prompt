from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import pandas as pd
import PyPDF2
import io
import google.generativeai as genai
from typing import List, Dict, Any
import os
from pydantic import BaseModel
import json
from dotenv import load_dotenv
from docx import Document

# Load environment variables
load_dotenv()

app = FastAPI(title="Call Transcript Analyzer", version="1.0.0")

# Setup templates
templates = Jinja2Templates(directory="templates")

# Configure Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY environment variable is required")
genai.configure(api_key=api_key)

class TranscriptAnalysis(BaseModel):
    patterns: List[str]
    conversation_flow: Dict[str, Any]
    key_intents: List[str]
    response_categories: List[str]
    system_prompt: str

class PromptRequest(BaseModel):
    company_name: str
    use_case: str
    language_preferences: List[str]
    additional_context: str = ""

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the main HTML interface"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/upload-transcript")
async def upload_transcript(file: UploadFile = File(...)):
    """Upload and analyze call transcript files (PDF, Word, or Excel)"""
    
    print(f"Received file: {file.filename}")  # Debug log
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    # Check file type
    file_extension = file.filename.lower().split('.')[-1]
    print(f"File extension: {file_extension}")  # Debug log
    
    try:
        if file_extension == 'pdf':
            print("Processing PDF file...")
            content = await extract_pdf_content(file)
        elif file_extension in ['docx', 'doc']:
            print("Processing Word document...")
            content = await extract_docx_content(file)
        elif file_extension in ['xlsx', 'xls', 'csv']:
            print("Processing Excel/CSV file...")
            content = await extract_excel_content(file)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Please upload PDF, Word, or Excel files.")
        
        print(f"Extracted content length: {len(content)}")  # Debug log
        
        # Analyze transcript with Gemini
        print("Starting Gemini analysis...")
        analysis = await analyze_transcript_with_gemini(content)
        print("Analysis completed successfully")
        
        return JSONResponse(content={
            "status": "success",
            "filename": file.filename,
            "analysis": analysis
        })
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        print(f"Unexpected error: {str(e)}")  # Debug log
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/upload-multiple-transcripts")
async def upload_multiple_transcripts(files: List[UploadFile] = File(...)):
    """Upload and analyze multiple call transcript files"""
    
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="No files uploaded")
    
    print(f"Received {len(files)} files")  # Debug log
    
    all_content = ""
    processed_files = []
    
    try:
        for file in files:
            if not file.filename:
                continue
                
            print(f"Processing file: {file.filename}")
            
            # Check file type
            file_extension = file.filename.lower().split('.')[-1]
            
            try:
                if file_extension == 'pdf':
                    content = await extract_pdf_content(file)
                elif file_extension in ['docx', 'doc']:
                    content = await extract_docx_content(file)
                elif file_extension in ['xlsx', 'xls', 'csv']:
                    content = await extract_excel_content(file)
                else:
                    print(f"Skipping unsupported file: {file.filename}")
                    continue
                
                # Add file separator and content
                all_content += f"\n\n=== TRANSCRIPT FROM FILE: {file.filename} ===\n\n"
                all_content += content
                
                processed_files.append({
                    "filename": file.filename,
                    "content_length": len(content),
                    "status": "processed"
                })
                
            except Exception as e:
                print(f"Error processing {file.filename}: {str(e)}")
                processed_files.append({
                    "filename": file.filename,
                    "status": "error",
                    "error": str(e)
                })
        
        if not all_content.strip():
            raise HTTPException(status_code=400, detail="No valid content extracted from uploaded files")
        
        print(f"Total extracted content length: {len(all_content)}")
        
        # Analyze combined transcripts with Gemini
        print("Starting Gemini analysis for multiple transcripts...")
        analysis = await analyze_multiple_transcripts_with_gemini(all_content, processed_files)
        print("Analysis completed successfully")
        
        return JSONResponse(content={
            "status": "success",
            "total_files": len(files),
            "processed_files": processed_files,
            "analysis": analysis
        })
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        print(f"Unexpected error: {str(e)}")  # Debug log
        raise HTTPException(status_code=500, detail=f"Error processing files: {str(e)}")

async def extract_docx_content(file: UploadFile) -> str:
    """Extract text content from Word document"""
    try:
        content = await file.read()
        doc = Document(io.BytesIO(content))
        
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        
        # Also extract text from tables if any
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
        
        if not text.strip():
            raise ValueError("No text content found in Word document")
            
        return text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading Word document: {str(e)}")

async def extract_pdf_content(file: UploadFile) -> str:
    """Extract text content from PDF file"""
    try:
        content = await file.read()
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
        
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        if not text.strip():
            raise ValueError("No text content found in PDF")
            
        return text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading PDF: {str(e)}")

async def extract_excel_content(file: UploadFile) -> str:
    """Extract text content from Excel/CSV file"""
    try:
        content = await file.read()
        
        if file.filename.lower().endswith('.csv'):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
        
        # Combine all text columns into a single string
        text_content = ""
        for column in df.columns:
            if df[column].dtype == 'object':  # Text columns
                text_content += f"{column}:\n"
                text_content += "\n".join(df[column].dropna().astype(str)) + "\n\n"
        
        if not text_content.strip():
            raise ValueError("No text content found in file")
            
        return text_content
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading Excel/CSV: {str(e)}")
async def analyze_multiple_transcripts_with_gemini(combined_content: str, file_info: List[Dict]) -> Dict[str, Any]:
    """Analyze multiple transcript files using Gemini and generate comprehensive system prompt"""
    
    if len(combined_content.strip()) < 100:
        raise HTTPException(status_code=400, detail="Combined transcript content is too short for analysis")
    
    # Create file summary for context
    file_summary = "\n".join([f"- {info['filename']} ({info.get('content_length', 0)} chars)" for info in file_info if info.get('status') == 'processed'])
    
    # Comprehensive prompt for multiple transcripts
    comprehensive_prompt = f"""
    You are an expert AI system prompt engineer. Analyze the following MULTIPLE call transcripts and create a COMPLETE, PRODUCTION-READY system prompt for a conversational AI bot based on the conversation patterns, company context, and interaction styles found across ALL transcripts.

    FILES ANALYZED:
    {file_summary}

    COMBINED TRANSCRIPTS TO ANALYZE:
    {combined_content[:8000]}  # Use more content for better analysis across multiple files

    Based on these multiple transcripts, create a comprehensive system prompt that:

    1. IDENTIFIES COMMON PATTERNS:
    - Extract the most common company name, agent roles, and purposes across all transcripts
    - Identify consistent conversation patterns and styles
    - Find recurring customer intents and response types
    - Determine the primary business domain and processes

    2. CREATES UNIFIED ROLE DEFINITION & IDENTITY:
    - Define a consistent AI assistant identity based on all conversations
    - Specify primary objectives that cover all use cases found
    - Establish the appropriate tone and communication style

    3. COMPREHENSIVE CONVERSATION FLOW MANAGEMENT:
    - Map out complete conversation stages that work for all scenarios
    - Include decision trees for different customer responses across all contexts
    - Define branching logic that handles various business situations
    - Cover edge cases and unexpected responses from multiple examples

    4. ROBUST RESPONSE CLASSIFICATION SYSTEM:
    - Identify ALL response categories found across transcripts
    - Provide examples for each category from actual conversations
    - Map appropriate actions to each response type
    - Include comprehensive JSON response format specifications

    5. UNIFIED LANGUAGE & COMMUNICATION STYLE:
    - Establish consistent language style, formality level, and tone
    - Handle multi-language scenarios if present across files
    - Include cultural sensitivity and appropriate communication patterns
    - Maintain professional consistency across all interaction types

    6. COMPREHENSIVE BUSINESS LOGIC & DOMAIN KNOWLEDGE:
    - Extract and consolidate all business processes, rates, policies, procedures
    - Include domain-specific information handling from all contexts
    - Define escalation triggers and procedures that cover all scenarios
    - Handle various business situations and competitor mentions

    7. ROBUST ERROR HANDLING & EDGE CASES:
    - Comprehensive unclear response management strategies
    - Escalation procedures for all types of complex issues
    - Graceful conversation ending protocols for various situations
    - Recovery strategies from different types of misunderstandings

    8. EXTENSIVE PRACTICAL EXAMPLES:
    - Include diverse conversation examples from all transcripts
    - Show expected inputs and outputs for different scenarios
    - Demonstrate edge case handling across various contexts
    - Provide comprehensive best practice guidelines

    CRITICAL FORMATTING REQUIREMENTS:
    - DO NOT use asterisks (*) anywhere in the prompt
    - Use clean formatting with dashes (-) or numbers for lists
    - Use clear section headers without asterisks
    - Professional formatting without markdown asterisks
    - Proper indentation and spacing for readability

    Generate a COMPLETE, COMPREHENSIVE, READY-TO-USE system prompt that captures the essence of ALL conversation styles, business contexts, and interaction patterns from the multiple transcripts. The prompt should be robust enough to handle the full range of scenarios found across all files.

    Return ONLY the system prompt - no additional commentary or analysis.
    """

    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(comprehensive_prompt)
        
        if not response.text:
            raise ValueError("Empty response from Gemini API")
        
        # Clean the generated prompt to remove any asterisks
        system_prompt = clean_system_prompt(response.text)
        
        return {
            "system_prompt": system_prompt,
            "total_transcript_length": len(combined_content),
            "files_processed": len([f for f in file_info if f.get('status') == 'processed']),
            "analysis_timestamp": pd.Timestamp.now().isoformat(),
            "prompt_length": len(system_prompt)
        }
        
    except Exception as e:
        print(f"Gemini API Error: {str(e)}")  # Log for debugging
        raise HTTPException(status_code=500, detail=f"Error analyzing multiple transcripts with Gemini: {str(e)}")

async def analyze_transcript_with_gemini(transcript_content: str) -> Dict[str, Any]:
    """Analyze transcript content using Gemini and generate complete system prompt"""
    
    if len(transcript_content.strip()) < 50:
        raise HTTPException(status_code=400, detail="Transcript content is too short for analysis")
    
    # Single comprehensive prompt that does both analysis and system prompt generation
    comprehensive_prompt = f"""
    You are an expert AI system prompt engineer. Analyze the following call transcript and create a COMPLETE, PRODUCTION-READY system prompt for a conversational AI bot based on the conversation patterns, company context, and interaction style found in the transcript.

    TRANSCRIPT TO ANALYZE:
    {transcript_content[:6000]}  # Use more content for better analysis

    Based on this transcript, create a comprehensive system prompt that includes:

    1. ROLE DEFINITION & IDENTITY:
    - Extract the company name, agent role, and purpose from the transcript
    - Define the AI assistant's identity based on the conversation context
    - Specify the primary objectives and conversation goals

    2. CONVERSATION FLOW MANAGEMENT:
    - Map out the complete conversation stages from greeting to closing
    - Include decision trees for different customer responses
    - Define branching logic based on customer intents
    - Handle edge cases and unexpected responses

    3. RESPONSE CLASSIFICATION SYSTEM:
    - Identify all response categories found in the transcript
    - Provide examples for each category based on actual conversation patterns
    - Map actions to each response type
    - Include JSON response format specifications

    4. LANGUAGE & COMMUNICATION STYLE:
    - Match the language style, formality level, and tone from the transcript
    - Handle multi-language scenarios if present (Hindi/English/Hinglish)
    - Include cultural sensitivity and appropriate honorifics
    - Maintain consistency with the original agent's communication style

    5. BUSINESS LOGIC & DOMAIN KNOWLEDGE:
    - Extract specific business processes (rates, policies, procedures)
    - Include domain-specific information handling
    - Define escalation triggers and procedures
    - Handle competitor mentions and comparisons

    6. ERROR HANDLING & EDGE CASES:
    - Unclear response management strategies
    - Escalation procedures for complex issues
    - Graceful conversation ending protocols
    - Recovery from misunderstandings

    7. PRACTICAL EXAMPLES:
    - Include actual conversation examples from the transcript
    - Show expected inputs and outputs
    - Demonstrate edge case handling
    - Provide best practice guidelines

    CRITICAL FORMATTING REQUIREMENTS:
    - DO NOT use asterisks (*) anywhere in the prompt
    - Use clean formatting with dashes (-) or numbers for lists
    - Use clear section headers without asterisks
    - Professional formatting without markdown asterisks
    - Proper indentation and spacing for readability

    Generate a COMPLETE, READY-TO-USE system prompt that captures the essence of the conversation style, business context, and interaction patterns from the transcript. The prompt should be comprehensive enough to handle similar conversations effectively.

    Return ONLY the system prompt - no additional commentary or analysis.
    """

    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(comprehensive_prompt)
        
        if not response.text:
            raise ValueError("Empty response from Gemini API")
        
        # Clean the generated prompt to remove any asterisks
        system_prompt = clean_system_prompt(response.text)
        
        return {
            "system_prompt": system_prompt,
            "transcript_length": len(transcript_content),
            "analysis_timestamp": pd.Timestamp.now().isoformat(),
            "prompt_length": len(system_prompt)
        }
        
    except Exception as e:
        print(f"Gemini API Error: {str(e)}")  # Log for debugging
        raise HTTPException(status_code=500, detail=f"Error analyzing transcript with Gemini: {str(e)}")

def clean_system_prompt(prompt_text: str) -> str:
    """Clean up system prompt by removing asterisks and improving formatting"""
    
    # Remove asterisks used for emphasis or bullet points
    cleaned_text = prompt_text.replace('*', '')
    
    # Fix any double spaces that might result from asterisk removal
    cleaned_text = ' '.join(cleaned_text.split())
    
    # Restore proper line breaks and formatting
    lines = cleaned_text.split('\n')
    formatted_lines = []
    
    for line in lines:
        line = line.strip()
        if line:
            formatted_lines.append(line)
        else:
            formatted_lines.append('')
    
    return '\n'.join(formatted_lines)

@app.post("/generate-custom-prompt")
async def generate_custom_prompt(request: PromptRequest):
    """Generate a custom system prompt based on specific requirements"""
    
    custom_prompt_request = f"""
    Create a detailed conversational AI system prompt for:

    Company: {request.company_name}
    Use Case: {request.use_case}
    Languages: {', '.join(request.language_preferences)}
    Additional Context: {request.additional_context}

    The system prompt should include:
    1. Role definition and objectives
    2. Conversation flow management
    3. Response classification system
    4. Multi-language handling
    5. Error handling procedures
    6. JSON response format
    7. Practical examples

    IMPORTANT FORMATTING REQUIREMENTS:
    - DO NOT use asterisks (*) for bullet points or emphasis
    - Use clean formatting with dashes (-) or numbers for lists
    - Use clear section headers without asterisks
    - Format should be professional and clean without markdown asterisks
    - Use proper indentation and spacing for readability

    Make it comprehensive and professional but tailored to this specific use case with clean formatting.
    """

    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(custom_prompt_request)
        
        return JSONResponse(content={
            "status": "success",
            "company": request.company_name,
            "use_case": request.use_case,
            "system_prompt": clean_system_prompt(response.text),
            "generated_at": pd.Timestamp.now().isoformat()
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating custom prompt: {str(e)}")

@app.get("/api-info")
async def api_info():
    """API health check and information"""
    return {
        "message": "Call Transcript Analyzer API",
        "version": "1.0.0",
        "supported_formats": ["PDF", "Word (.docx)", "Excel (.xlsx, .xls)", "CSV"],
        "features": ["Single file upload", "Multiple file upload", "Comprehensive analysis"],
        "endpoints": {
            "home": "/",
            "upload_single_transcript": "/upload-transcript",
            "upload_multiple_transcripts": "/upload-multiple-transcripts",
            "generate_custom_prompt": "/generate-custom-prompt",
            "health": "/health",
            "api_docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": pd.Timestamp.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)