"""Web Page Summarizer Chat Application

This Flask application provides a chat-like interface for summarizing web pages.
It uses BeautifulSoup for web scraping and the Hugging Face transformers library
with the BART-CNN model for text summarization.

The application includes optimizations such as:
- GPU acceleration when available
- Content and summary caching
- Parallel processing for large texts
- Special handling for Wikipedia pages

Author: Your Name
Version: 1.0.0
"""

# Standard library imports
import os
import re
import time
import functools
import concurrent.futures

# Third-party imports
import torch
import requests
from flask import Flask, render_template, request, jsonify
from bs4 import BeautifulSoup
from transformers import pipeline
from newspaper import Article
import nltk

# Initialize Flask application
app = Flask(__name__)

# Download 'punkt' if you haven't already
try:
    nltk.data.find('tokenizers/punkt')
except nltk.downloader.DownloadError:
    nltk.download('punkt')

# Set device for PyTorch (use GPU if available)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Device set to use {device}")

# Initialize the summarization pipeline with optimizations
summarizer = pipeline(
    "summarization", 
    model="facebook/bart-large-cnn",
    device=device,
    framework="pt"
)

# Cache implementation for storing fetched content and generated summaries
content_cache = {}
summary_cache = {}

def cache_result(func):
    """Decorator that caches function results based on the first argument.
    
    This decorator is used to cache the results of expensive operations like
    web scraping and text summarization to improve performance for repeated requests.
    
    Args:
        func: The function to be cached
        
    Returns:
        wrapper: The wrapped function with caching functionality
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Use the first argument (URL or text) as the cache key
        key = args[0]
        cache_dict = content_cache if func.__name__ == 'get_webpage_content' else summary_cache
        
        if key in cache_dict:
            print(f"Cache hit for {func.__name__}")
            return cache_dict[key]
        
        result = func(*args, **kwargs)
        cache_dict[key] = result
        return result
    return wrapper

@cache_result
def get_webpage_content(url):
    """Extract and clean the main content from a webpage.
    
    This function fetches a webpage, removes non-content elements like scripts,
    styles, navigation, etc., and extracts the main text content. It has special
    handling for Wikipedia pages to better extract article content.
    
    Args:
        url (str): The URL of the webpage to fetch and process
        
    Returns:
        str: The cleaned text content from the webpage
        
    Raises:
        Exception: If there's an error fetching or processing the webpage
    """
    try:
        # Set a user agent to avoid being blocked by some websites
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Remove script, style elements and navigation/sidebar elements
        for element in soup(["script", "style", "nav", "header", "footer", "aside"]):
            element.decompose()
            
        # For Wikipedia specifically
        if 'wikipedia.org' in url:
            # Try to get the main content
            main_content = soup.find('div', {'id': 'mw-content-text'})
            if main_content:
                # Further clean up Wikipedia-specific elements
                for div in main_content.find_all(['div', 'table'], class_=['toc', 'infobox', 'navbox', 'vertical-navbox', 'metadata', 'tmbox', 'mbox']):
                    div.decompose()
                    
                # Extract paragraphs from the main content
                paragraphs = main_content.find_all('p')
                text = ' '.join(p.get_text() for p in paragraphs)
            else:
                # Fallback to general extraction
                text = soup.get_text()
        else:
            # General extraction for non-Wikipedia sites
            text = soup.get_text()
            
        # Clean up the text
        # Replace multiple spaces and newlines with a single space
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might interfere with summarization
        text = re.sub(r'[\^\*\[\]\{\}\|<>]', '', text)
        
        # Remove citation brackets common in Wikipedia (e.g., [1], [2], etc.)
        text = re.sub(r'\[\d+\]', '', text)
        
        # Normalize spaces
        text = text.strip()
        
        return text
    except Exception as e:
        return str(e)

@cache_result
def generate_summary(text):
    """Generate a summary of the provided text using the BART-CNN model.
    
    This function processes the input text, splits it into manageable chunks if needed,
    and generates a summary using the Hugging Face transformers pipeline. It handles
    the text in two parts: an introduction (first 2000 characters) and the remaining content.
    
    The function uses parallel processing for efficiency and returns the summary as
    bullet points for better readability in the chat interface.
    
    Args:
        text (str): The text content to summarize
        
    Returns:
        str: A bullet-point formatted summary of the text
        
    Raises:
        Exception: If there's an error during the summarization process
    """
    try:
        if not text or len(text.strip()) == 0:
            return '• No content found to summarize.'

        # For Wikipedia articles, try to extract the first few paragraphs for a better introduction
        intro_text = text[:2000]  # Get the first 2000 characters for intro summary
        
        # Split remaining text into smaller chunks if it's too long
        max_chunk_length = 1024
        full_text = text[2000:] if len(text) > 2000 else ""
        chunks = [full_text[i:i + max_chunk_length] for i in range(0, len(full_text), max_chunk_length)]
        
        # Limit the number of chunks to process for very long texts
        max_chunks = 4  # Reduced from 5 to 4 since we're doing intro separately
        if len(chunks) > max_chunks:
            print(f"Limiting analysis to first {max_chunks} chunks of text plus intro")
            chunks = chunks[:max_chunks]
        
        summaries = []
        
        # Process chunks in parallel
        def process_chunk(chunk, is_intro=False):
            """Process a text chunk and generate a summary using the BART-CNN model.
            
            This function configures different summarization parameters based on whether
            the chunk is from the introduction section or the main content, then uses the
            Hugging Face transformers pipeline to generate a summary.
            
            Args:
                chunk (str): The text chunk to summarize
                is_intro (bool, optional): Whether this chunk is from the introduction section. 
                                          Defaults to False.
            
            Returns:
                str or None: The generated summary text for the chunk, or None if the chunk is too small
            """
            if len(chunk) < 50:  # Skip very small chunks
                return None
                
            # Use different parameters for intro vs. body text
            if is_intro:
                # For intro, we want more detail
                summary = summarizer(chunk, max_length=300, min_length=75, do_sample=False, batch_size=1)
            else:
                # For body text, more concise
                summary = summarizer(chunk, max_length=200, min_length=40, do_sample=False, batch_size=1)
                
            return summary[0]['summary_text']
        
        # Process intro first
        if intro_text:
            intro_summary = process_chunk(intro_text, is_intro=True)
            if intro_summary:
                summaries.append(intro_summary)
        
        # Process remaining chunks in parallel if there's more content
        if chunks and any(len(chunk) > 50 for chunk in chunks):
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(os.cpu_count(), len(chunks))) as executor:
                results = list(executor.map(lambda chunk: process_chunk(chunk, is_intro=False), chunks))
                
            # Filter out None results
            chunk_summaries = [result for result in results if result is not None]
            summaries.extend(chunk_summaries)
        
        if not summaries:
            return '• Content is too short to generate a meaningful summary.'

        # Convert the combined summary into bullet points
        combined_summary = ' '.join(summaries)
        # Safely split sentences and handle edge cases
        sentences = []
        for s in combined_summary.split('.'):
            s = s.strip()
            if len(s) > 0:
                sentences.append(s)
        
        # Create bullet points with proper error handling
        bullet_points = []
        for s in sentences:
            if len(s.strip()) > 0:
                bullet_points.append('• ' + s + '.')
        
        return '\n'.join(bullet_points)
    except Exception as e:
        return str(e)

@app.route('/')
def index():
    return render_template('new_index.html')

@app.route('/summarize', methods=['POST'])
def summarize():
    data = request.get_json()
    url = data.get('url')

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    try:
        content = get_webpage_content(url)
        if not content:
            return jsonify({'error': 'Could not extract content from this URL.'}), 500

        summary = generate_summary(content)
        
        if not summary:
            return jsonify({'error': 'Could not generate summary for this URL.'}), 500

        return jsonify({'summary': summary})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)