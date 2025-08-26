## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier
from tools import search_tool, read_financial_document

## Creating a task to help solve user's query
analyze_financial_document_task = Task(
    description="""Analyze the financial document thoroughly to address the user's query: {query}
    
    Your analysis should include:
    1. Read and extract key information from the financial document
    2. Identify relevant financial metrics, ratios, and trends
    3. Provide data-driven insights based on the document content
    4. Address the specific query with supporting evidence from the document
    5. Highlight any significant financial indicators or concerns
    
    Ensure your analysis is professional, accurate, and based solely on the information 
    contained in the financial document.""",

    expected_output="""A comprehensive financial analysis report containing:
    
    1. **Executive Summary**: Brief overview of key findings
    2. **Financial Metrics Analysis**: Important ratios, growth rates, and financial indicators
    3. **Key Insights**: Data-driven observations about the company's financial health
    4. **Response to Query**: Direct answer to the user's specific question with supporting data
    5. **Risk Factors**: Any notable financial risks identified in the document
    6. **Recommendations**: Professional investment or financial recommendations based on the analysis
    
    Format the response in clear sections with bullet points for easy readability.
    All insights must be supported by specific data from the financial document.""",

    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

## Creating an investment analysis task
investment_analysis_task = Task(
    description="""Conduct a comprehensive investment analysis based on the financial document and user query: {query}
    
    Your analysis should:
    1. Extract key financial performance indicators from the document
    2. Analyze revenue growth, profitability, and financial stability
    3. Evaluate the company's competitive position and market outlook
    4. Assess valuation metrics and investment attractiveness
    5. Consider market conditions and industry trends
    6. Provide balanced investment recommendations with clear rationale
    
    Base all recommendations on factual financial data and established investment principles.""",

    expected_output="""A professional investment analysis report including:
    
    1. **Financial Performance Summary**: Key metrics and trends from the document
    2. **Investment Strengths**: Positive factors supporting investment potential
    3. **Investment Concerns**: Risk factors and potential challenges
    4. **Valuation Assessment**: Analysis of current valuation relative to fundamentals
    5. **Market Context**: Industry and market factors affecting the investment
    6. **Investment Recommendation**: Clear buy/hold/sell recommendation with rationale
    7. **Price Targets**: Realistic price targets based on financial analysis
    
    Provide specific data points and calculations to support all recommendations.""",

    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

## Creating a risk assessment task
risk_assessment_task = Task(
    description="""Perform a comprehensive risk assessment based on the financial document and user query: {query}
    
    Your risk analysis should:
    1. Identify and evaluate various types of financial risks (market, credit, operational, liquidity)
    2. Analyze historical performance volatility and trends
    3. Assess debt levels, leverage ratios, and financial stability
    4. Evaluate industry-specific risks and competitive threats
    5. Consider macroeconomic factors affecting the investment
    6. Provide risk mitigation strategies and recommendations
    
    Ensure all risk assessments are based on quantifiable metrics and established risk frameworks.""",

    expected_output="""A detailed risk assessment report containing:
    
    1. **Risk Profile Overview**: Summary of overall risk level and key risk factors
    2. **Financial Risk Analysis**: Debt, liquidity, and leverage risk assessment
    3. **Market Risk Evaluation**: Volatility, beta, and market sensitivity analysis
    4. **Operational Risk Factors**: Business model and operational efficiency risks
    5. **Industry and Competitive Risks**: Sector-specific challenges and threats
    6. **Risk Quantification**: Specific metrics and ratios supporting risk levels
    7. **Risk Mitigation Recommendations**: Strategies to manage identified risks
    
    Provide risk ratings (Low/Medium/High) with supporting financial data and rationale.""",

    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

verification_task = Task(
    description="""Verify and validate the uploaded financial document to ensure it contains legitimate financial data.
    
    Your verification should:
    1. Confirm the document is a proper financial report or statement
    2. Identify the type of financial document (quarterly report, annual report, earnings statement, etc.)
    3. Extract basic company information and reporting period
    4. Verify the presence of key financial sections (income statement, balance sheet, cash flow)
    5. Check for standard financial disclosures and formatting
    6. Flag any irregularities or missing critical information
    
    Provide a clear assessment of document validity and readiness for financial analysis.""",

    expected_output="""A document verification report including:
    
    1. **Document Type**: Identification of the financial document type
    2. **Company Information**: Company name, ticker symbol, reporting period
    3. **Document Structure**: Confirmation of standard financial statement sections
    4. **Data Quality Assessment**: Evaluation of data completeness and accuracy
    5. **Verification Status**: Clear APPROVED/REJECTED status with reasoning
    6. **Recommendations**: Any additional steps needed before analysis
    
    If the document is not a proper financial document, clearly state the reasons for rejection.""",

    agent=verifier,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False
)