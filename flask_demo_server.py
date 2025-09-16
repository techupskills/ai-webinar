#!/usr/bin/env python3
"""
Flask Web Server for AI Demo Backend
Provides REST API endpoints for the visual demo interface
"""

from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS
import os
import json
import time
import threading
from pathlib import Path
import tempfile
import ollama
from rag_demo import RAGSystem, DocumentProcessor
from ai_agent_demo import BusinessAgent

app = Flask(__name__)
CORS(app)

# Global instances
rag_system = None
business_agent = None
upload_folder = tempfile.mkdtemp()

def initialize_systems():
    """Initialize AI systems in background thread"""
    global rag_system, business_agent
    
    print("🚀 Initializing AI systems...")
    try:
        rag_system = RAGSystem()
        business_agent = BusinessAgent()
        print("✅ AI systems ready!")
    except Exception as e:
        print(f"❌ Error initializing AI systems: {e}")

# Start initialization in background
init_thread = threading.Thread(target=initialize_systems)
init_thread.daemon = True
init_thread.start()

@app.route('/')
def index():
    """Serve the main demo interface"""
    try:
        with open('demo_interface.html', 'r') as f:
            return f.read()
    except FileNotFoundError:
        return """
        <h1>Demo Interface Not Found</h1>
        <p>Please make sure demo_interface.html is in the same directory as this script.</p>
        <p>You can access the API endpoints directly:</p>
        <ul>
            <li>POST /api/rag/compare - RAG comparison</li>
            <li>POST /api/agent/run - Run agent scenario</li>
            <li>POST /api/upload - Upload document</li>
        </ul>
        """

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "rag_ready": rag_system is not None,
        "agent_ready": business_agent is not None,
        "ollama_available": check_ollama()
    })

def check_ollama():
    """Check if Ollama is available"""
    try:
        ollama.list()
        return True
    except:
        return False

@app.route('/api/upload', methods=['POST'])
def upload_document():
    """Handle document upload for RAG processing"""
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    try:
        # Save uploaded file
        filename = file.filename
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        # Process with RAG system if available
        if rag_system:
            rag_system.add_document(filepath, {"uploaded": True})
            
        return jsonify({
            "success": True,
            "filename": filename,
            "message": "Document uploaded and processed successfully"
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/rag/compare', methods=['POST'])
def rag_compare():
    """Compare generic AI vs RAG responses"""
    data = request.get_json()
    question = data.get('question', '')
    
    if not question:
        return jsonify({"error": "Question is required"}), 400
    
    try:
        # Simulate processing time for demo effect
        time.sleep(1)
        
        # Generate responses
        if rag_system:
            generic_response = rag_system.generic_query(question)
            rag_response = rag_system.rag_query(question)
        else:
            # Fallback responses for demo
            generic_response = get_sample_generic_response(question)
            rag_response = get_sample_rag_response(question)
        
        responses = {
            "question": question,
            "generic_response": generic_response,
            "rag_response": rag_response,
            "timestamp": time.time()
        }
        
        return jsonify(responses)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/agent/run', methods=['POST'])
def run_agent():
    """Run AI agent scenario"""
    data = request.get_json()
    scenario = data.get('scenario', 'expense')
    
    try:
        # Simulate processing time
        time.sleep(2)
        
        if business_agent:
            if scenario == 'expense':
                result = business_agent.process_expense_request(1)
            elif scenario == 'customer':
                result = business_agent.handle_customer_inquiry(1)
            elif scenario == 'analytics':
                result = business_agent.calculate_department_expenses('Sales')
            else:
                result = {"error": "Unknown scenario"}
        else:
            # Fallback demo data
            result = get_sample_agent_result(scenario)
        
        return jsonify({
            "scenario": scenario,
            "result": result,
            "timestamp": time.time()
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def get_sample_generic_response(question):
    """Sample generic AI responses for demo"""
    responses = {
        "compliance": "Compliance requirements typically include following relevant laws and regulations, maintaining proper documentation, training employees, and conducting regular audits. The specific requirements depend on your industry and location.",
        "data retention": "Data retention policies generally specify how long different types of data should be kept. This varies by data type, legal requirements, and business needs.",
        "penalties": "Non-compliance penalties can include fines, legal action, loss of licenses, reputational damage, and operational restrictions.",
        "training": "Employee training requirements vary by industry and role. Common training includes safety procedures, compliance policies, and job-specific skills."
    }
    
    q = question.lower()
    if 'compliance' in q or 'requirement' in q:
        return responses['compliance']
    elif 'retention' in q or 'data' in q:
        return responses['data retention']
    elif 'penalt' in q or 'fine' in q:
        return responses['penalties']
    elif 'training' in q:
        return responses['training']
    else:
        return "I can provide general information, but I don't have access to your specific documents or policies."

def get_sample_rag_response(question):
    """Sample RAG responses for demo"""
    responses = {
        "compliance": "According to your compliance manual, key requirements include: (1) Monthly compliance audits by designated officers, (2) Employee certification within 30 days of hire, (3) Quarterly reporting to regulatory bodies, (4) Data encryption using AES-256 standards, and (5) Incident reporting within 24 hours.",
        "data retention": "Your policy specifies: customer data retained for 7 years from last transaction, employee records for 10 years post-termination, financial records for 7 years, and security logs for 3 years. Personal data must be purged within 30 days of deletion request per GDPR.",
        "penalties": "Your manual outlines: Level 1 violations ($1,000-$10,000 fines), Level 2 violations ($10,000-$100,000 fines plus remediation), Level 3 violations ($100,000+ fines and potential criminal charges). Repeat violations double penalties.",
        "training": "Required training includes: Initial compliance certification (8 hours), annual refresher (4 hours), role-specific data handler training (12 hours), and quarterly security awareness (1 hour). All documented in training management system."
    }
    
    q = question.lower()
    if 'compliance' in q or 'requirement' in q:
        return responses['compliance']
    elif 'retention' in q or 'data' in q:
        return responses['data retention']
    elif 'penalt' in q or 'fine' in q:
        return responses['penalties']
    elif 'training' in q:
        return responses['training']
    else:
        return "Based on your uploaded documents, I can see specific policies and procedures that address your question. However, this specific topic may need additional documentation."

def get_sample_agent_result(scenario):
    """Sample agent results for demo"""
    if scenario == 'expense':
        return {
            "status": "pending_executive_approval",
            "amount": 2850.0,
            "employee": "John Smith",
            "category": "Travel",
            "reason": "Amount exceeds manager approval limit",
            "next_steps": "Forwarded to CFO for review",
            "estimated_time": "24-48 hours"
        }
    elif scenario == 'customer':
        return {
            "status": "escalated",
            "customer": "ABC Corp",
            "inquiry_type": "billing",
            "priority": "high",
            "ai_response": "Thank you for contacting us about the invoice discrepancy. I've reviewed your account and identified the issue with invoice #12345. Our billing specialist will contact you within 2 hours with a resolution.",
            "routing": "senior_billing_specialist",
            "estimated_resolution": "2-4 hours"
        }
    elif scenario == 'analytics':
        return {
            "department": "Sales",
            "total_expenses": 47380.0,
            "employee_count": 20,
            "average_per_employee": 2369.0,
            "vs_last_quarter": "+12%",
            "top_category": "Travel (65%)",
            "recommendation": "Review travel policy - expenses trending above budget"
        }

@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('.', filename)

if __name__ == '__main__':
    print("🌐 Starting Demo Web Server...")
    print("="*50)
    print("🔗 Demo Interface: http://localhost:5000")
    print("🔗 Health Check: http://localhost:5000/api/health")
    print("="*50)
    
    # Create sample compliance document if it doesn't exist
    create_sample_documents()
    
    app.run(host='0.0.0.0', port=5000, debug=True)

def create_sample_documents():
    """Create sample documents for the demo"""
    docs_dir = Path("sample_documents")
    docs_dir.mkdir(exist_ok=True)
    
    # Sample compliance manual
    compliance_content = """
COMPANY COMPLIANCE MANUAL
Version 2.1 - September 2024

SECTION 1: OVERVIEW
This manual outlines the compliance requirements for all employees and contractors.

SECTION 2: DATA PROTECTION REQUIREMENTS
- All customer data must be encrypted using AES-256 encryption
- Personal data must be purged within 30 days of deletion request (GDPR compliance)
- Data access must be logged and monitored continuously

SECTION 3: KEY COMPLIANCE REQUIREMENTS
3.1 Monthly Compliance Audits
Designated compliance officers must conduct monthly audits of all departments.

3.2 Employee Certification
All new employees must complete compliance certification within 30 days of hire.

3.3 Quarterly Reporting
Quarterly compliance reports must be submitted to regulatory bodies by the 15th of each quarter.

3.4 Data Encryption Standards
All data in transit and at rest must use AES-256 encryption standards.

3.5 Incident Reporting
Security incidents must be reported within 24 hours to the compliance team.

SECTION 4: DATA RETENTION POLICIES
4.1 Customer Data: Retained for 7 years from last transaction
4.2 Employee Records: Retained for 10 years post-termination
4.3 Financial Records: Retained for 7 years
4.4 Security Logs: Retained for 3 years
4.5 Personal Data: Must be purged within 30 days of deletion request per GDPR

SECTION 5: TRAINING REQUIREMENTS
5.1 Initial Compliance Certification: 8 hours (mandatory)
5.2 Annual Refresher Training: 4 hours (all employees)
5.3 Role-Specific Data Handler Training: 12 hours (data handlers only)
5.4 Quarterly Security Awareness: 1 hour sessions
All training must be documented in the company training management system.

SECTION 6: MONITORING AND ENFORCEMENT
Regular monitoring ensures compliance with all policies outlined in this manual.

SECTION 7: PENALTIES AND VIOLATIONS
7.1 Level 1 Violations: $1,000 - $10,000 fines
7.2 Level 2 Violations: $10,000 - $100,000 fines plus mandatory remediation
7.3 Level 3 Violations: $100,000+ fines and potential criminal charges
7.4 Repeat violations result in doubled penalty amounts

SECTION 8: CONTACT INFORMATION
Compliance Office: compliance@company.com
Emergency Hotline: 1-800-COMPLY
"""
    
    compliance_file = docs_dir / "compliance_manual.txt"
    with open(compliance_file, 'w') as f:
        f.write(compliance_content)
    
    print(f"📄 Created sample document: {compliance_file}")
