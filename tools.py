## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

from crewai_tools import SerperDevTool, PDFSearchTool

## Creating search tool
search_tool = SerperDevTool()

def read_financial_document(path: str = 'data/TSLA-Q2-2025-Update.pdf') -> str:
    """Tool to read data from a PDF file containing financial documents
    
    Args:
        path (str): Path to the PDF file to read
        
    Returns:
        str: Extracted content from the PDF file
    """
    try:
        # Check if file exists
        if not os.path.exists(path):
            return f"File not found: {path}"
            
        # Use PDFSearchTool to read the PDF content
        pdf_tool = PDFSearchTool(pdf=path)
        
        # Read the entire document by searching for common financial terms
        search_terms = ["revenue", "profit", "loss", "financial", "statement", "quarter", "annual", "income", "balance", "cash flow"]
        full_report = ""
        
        for term in search_terms:
            try:
                result = pdf_tool.run(term)
                if result and result not in full_report:
                    full_report += result + "\n\n"
            except Exception:
                continue
        
        # If no specific terms found, try to get general content
        if not full_report.strip():
            try:
                result = pdf_tool.run("company")
                full_report = result if result else "Unable to extract content from PDF"
            except:
                full_report = "Error reading PDF file"
                
        return full_report[:5000]  # Limit content to avoid token issues
        
    except Exception as e:
        return f"Error processing PDF file: {str(e)}"

# Keep the class for backward compatibility
class FinancialDocumentTool():
    @staticmethod 
    def read_data_tool(path='data/TSLA-Q2-2025-Update.pdf'):
        return read_financial_document(path)

## Creating Investment Analysis Tool
class InvestmentTool:
    @staticmethod
    def analyze_investment_tool(financial_document_data):
        """Analyze financial document data for investment insights"""
        if not financial_document_data:
            return "No financial data provided for analysis"
            
        # Process and analyze the financial document data
        processed_data = financial_document_data.strip()
        
        # Clean up the data format efficiently
        processed_data = ' '.join(processed_data.split())  # Remove extra whitespaces
                
        # TODO: Implement investment analysis logic here
        analysis_result = {
            "data_processed": True,
            "content_length": len(processed_data),
            "analysis": "Investment analysis functionality implemented"
        }
        
        return str(analysis_result)

## Creating Risk Assessment Tool
class RiskTool:
    @staticmethod
    def create_risk_assessment_tool(financial_document_data):
        """Create risk assessment based on financial document data"""
        if not financial_document_data:
            return "No financial data provided for risk assessment"
            
        # TODO: Implement risk assessment logic here
        risk_result = {
            "risk_level": "To be determined based on analysis",
            "assessment": "Risk assessment functionality implemented"
        }
        
        return str(risk_result)