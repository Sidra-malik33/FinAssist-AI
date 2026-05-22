from PyPDF2 import PdfReader
from io import BytesIO
import re

async def parse_financial_doc(file):
    content = await file.read()
    
    if file.filename.endswith('.pdf'):
        reader = PdfReader(BytesIO(content))
        text = "\n".join([
            page.extract_text() or ""
            for page in reader.pages
        ])
        return text  # ← return plain text, not a dict
    
    if file.filename.endswith('.csv'):
        return content.decode('utf-8')
    
    return ""


def extract_credit_signals(text: str) -> dict:
    """Use LLM to extract credit signals — works on ANY bank statement format"""
    import os
    from groq import Groq
    
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""You are a financial analyst. Extract credit risk data from this bank statement.

BANK STATEMENT TEXT:
{text[:3000]}

Return ONLY a valid JSON object with these exact keys:
{{
    "total_credits": <total deposits or income as a number, no $ sign>,
    "total_debits": <total withdrawals or expenses as a number, no $ sign>,
    "opening_balance": <opening/previous balance as number or null>,
    "closing_balance": <ending/closing balance as number or null>
}}

Rules:
- total_credits = total money coming IN (deposits, income, credits)
- total_debits = total money going OUT (withdrawals, expenses, payments)
- Return ONLY the JSON, no explanation, no markdown
- If a value cannot be found, use null"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        
        import json
        result_text = response.choices[0].message.content.strip()
        # Clean any markdown if present
        result_text = result_text.replace('```json', '').replace('```', '').strip()
        data = json.loads(result_text)
        
        signals = {}
        if data.get('total_credits'):
            signals['total_credits'] = float(data['total_credits'])
        if data.get('total_debits'):
            signals['total_debits'] = float(data['total_debits'])
        if data.get('opening_balance'):
            signals['opening_balance'] = float(data['opening_balance'])
        if data.get('closing_balance'):
            signals['closing_balance'] = float(data['closing_balance'])
        
        # Calculate DTI and risk
        if signals.get('total_credits') and signals.get('total_debits'):
            dti = signals['total_debits'] / signals['total_credits']
            signals['debt_to_income_ratio'] = round(dti, 2)
            signals['risk_flag'] = (
                "HIGH" if dti > 0.6 else
                "MEDIUM" if dti > 0.4 else
                "LOW"
            )
        
        return signals
        
    except Exception as e:
        return {"error": str(e)}
    