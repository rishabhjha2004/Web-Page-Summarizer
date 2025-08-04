# Web Page Summarizer

A web application that generates concise summaries of web pages when provided with a URL. The application uses BART (from Facebook/Meta) for text summarization and provides a clean, user-friendly interface.

## Features

- Simple and intuitive user interface
- URL validation
- Automatic web page content extraction
- AI-powered text summarization
- Error handling and loading states

## Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

## Installation

1. Clone this repository or download the files

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   - On Windows:
     ```bash
     .\venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

1. Make sure your virtual environment is activated

2. Run the Flask application:
   ```bash
   python app.py
   ```

3. Open your web browser and navigate to:
   ```
   http://localhost:5000
   ```

## Usage

1. Enter a valid URL in the input field
2. Click the "Summarize" button
3. Wait for the summary to be generated
4. The summary will appear below the input field

## Technical Details

- Backend: Flask (Python)
- Frontend: HTML, CSS, JavaScript
- Text Extraction: BeautifulSoup4
- Summarization: BART (facebook/bart-large-cnn)

## Error Handling

The application handles various types of errors:
- Invalid URLs
- Failed webpage fetching
- Summarization errors

## Notes

- The summarization process may take a few moments depending on the length of the content
- The first request might take longer as the model needs to be loaded
- For best results, ensure the URL is accessible and contains meaningful text content