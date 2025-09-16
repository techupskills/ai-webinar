#!/usr/bin/env python3
"""
AI Agent Demo - Business Process Automation
Demonstrates an AI agent that can query databases, perform calculations, and make business decisions
"""

import os
import sqlite3
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import ollama
from dataclasses import dataclass
from enum import Enum

class AgentAction(Enum):
    QUERY_DATABASE = "query_database"
    CALCULATE = "calculate"
    MAKE_DECISION = "make_decision"
    SEND_NOTIFICATION = "send_notification"

@dataclass
class ExpenseRequest:
    id: int
    employee_name: str
    amount: float
    category: str
    description: str
    date_submitted: str
    manager: str
    status: str = "pending"

@dataclass
class CustomerInquiry:
    id: int
    customer_name: str
    inquiry_type: str
    priority: str
    description: str
    date_created: str
    status: str = "open"

class DatabaseManager:
    """Manages SQLite database operations"""
    
    def __init__(self, db_path: str = "business_data.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with sample data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY,
                employee_name TEXT,
                amount REAL,
                category TEXT,
                description TEXT,
                date_submitted TEXT,
                manager TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY,
                customer_name TEXT,
                inquiry_type TEXT,
                priority TEXT,
                description TEXT,
                date_created TEXT,
                status TEXT DEFAULT 'open'
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY,
                name TEXT,
                department TEXT,
                manager TEXT,
                expense_limit REAL,
                email TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS business_rules (
                id INTEGER PRIMARY KEY,
                rule_name TEXT,
                rule_type TEXT,
                conditions TEXT,
                actions TEXT
            )
        """)
        
        # Insert sample data
        self.insert_sample_data(cursor)
        
        conn.commit()
        conn.close()
    
    def insert_sample_data(self, cursor):
        """Insert sample business data"""
        
        # Sample employees
        employees = [
            (1, "John Smith", "Sales", "Sarah Johnson", 2000.0, "john.smith@company.com"),
            (2, "Maria Garcia", "Engineering", "David Chen", 5000.0, "maria.garcia@company.com"),
            (3, "Alex Thompson", "Marketing", "Sarah Johnson", 1500.0, "alex.thompson@company.com"),
            (4, "Sarah Johnson", "Management", "CEO", 10000.0, "sarah.johnson@company.com"),
            (5, "David Chen", "Engineering", "CTO", 8000.0, "david.chen@company.com")
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO employees (id, name, department, manager, expense_limit, email)
            VALUES (?, ?, ?, ?, ?, ?)
        """, employees)
        
        # Sample expense requests
        expenses = [
            (1, "John Smith", 850.0, "Travel", "Flight to client meeting in Chicago", "2024-09-10", "Sarah Johnson"),
            (2, "Maria Garcia", 1200.0, "Equipment", "New laptop for development work", "2024-09-12", "David Chen"),
            (3, "Alex Thompson", 300.0, "Marketing", "Conference registration fee", "2024-09-14", "Sarah Johnson"),
            (4, "John Smith", 2500.0, "Travel", "International conference in London", "2024-09-15", "Sarah Johnson")
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO expenses (id, employee_name, amount, category, description, date_submitted, manager)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, expenses)
        
        # Sample customer inquiries
        inquiries = [
            (1, "ABC Corp", "billing", "high", "Question about invoice discrepancy", "2024-09-14"),
            (2, "XYZ Industries", "technical", "medium", "Integration API not working", "2024-09-15"),
            (3, "Global Solutions", "sales", "low", "Interested in enterprise package", "2024-09-15")
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO customers (id, customer_name, inquiry_type, priority, description, date_created)
            VALUES (?, ?, ?, ?, ?, ?)
        """, inquiries)
        
        # Business rules
        rules = [
            (1, "expense_auto_approve", "expense", 
             json.dumps({"amount_under": 500, "category_allowed": ["Office Supplies", "Meals"]}),
             json.dumps({"action": "auto_approve", "notify": ["employee", "manager"]})),
            
            (2, "expense_manager_review", "expense",
             json.dumps({"amount_between": [500, 2000]}),
             json.dumps({"action": "require_manager_approval", "notify": ["manager"]})),
            
            (3, "expense_executive_review", "expense",
             json.dumps({"amount_over": 2000}),
             json.dumps({"action": "require_executive_approval", "notify": ["manager", "executive"]})),
            
            (4, "customer_priority_routing", "customer",
             json.dumps({"priority": "high"}),
             json.dumps({"action": "immediate_assignment", "notify": ["manager", "agent"]}))
        ]
        
        cursor.executemany("""
            INSERT OR IGNORE INTO business_rules (id, rule_name, rule_type, conditions, actions)
            VALUES (?, ?, ?, ?, ?)
        """, rules)
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """Execute a database query and return results"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute(query, params)
            results = [dict(row) for row in cursor.fetchall()]
            conn.commit()
            return results
        except Exception as e:
            print(f"Database error: {e}")
            return []
        finally:
            conn.close()

class BusinessAgent:
    """AI Agent that can handle business processes"""
    
    def __init__(self, model_name: str = "llama3.2:3b"):
        self.model_name = model_name
        self.db = DatabaseManager()
        self.conversation_history = []
        
        # Check Ollama model
        self._check_ollama_model()
    
    def _check_ollama_model(self):
        """Check if the Ollama model is available"""
        try:
            models = ollama.list()
            available_models = [model['name'] for model in models['models']]
            if self.model_name not in available_models:
                print(f"Model {self.model_name} not found. Pulling...")
                ollama.pull(self.model_name)
        except Exception as e:
            print(f"Error checking Ollama model: {e}")
    
    def query_database(self, table: str, conditions: str = "", params: tuple = ()) -> List[Dict]:
        """Query the database with natural language description"""
        if conditions:
            query = f"SELECT * FROM {table} WHERE {conditions}"
        else:
            query = f"SELECT * FROM {table}"
        
        return self.db.execute_query(query, params)
    
    def calculate(self, expression: str) -> float:
        """Perform calculations safely"""
        try:
            # Simple calculator - in production, use a proper math parser
            allowed_chars = set('0123456789+-*/.()')
            if all(c in allowed_chars or c.isspace() for c in expression):
                return eval(expression)
            else:
                raise ValueError("Invalid characters in expression")
        except Exception as e:
            print(f"Calculation error: {e}")
            return 0.0
    
    def get_business_rules(self, rule_type: str) -> List[Dict]:
        """Get business rules for a specific type"""
        return self.query_database("business_rules", "rule_type = ?", (rule_type,))
    
    def process_expense_request(self, expense_id: int) -> Dict[str, Any]:
        """Process an expense request using business rules"""
        print(f"\n🔍 Processing Expense Request #{expense_id}")
        
        # Get expense details
        expense_data = self.query_database("expenses", "id = ?", (expense_id,))
        if not expense_data:
            return {"status": "error", "message": "Expense not found"}
        
        expense = expense_data[0]
        amount = expense['amount']
        category = expense['category']
        employee = expense['employee_name']
        
        print(f"Employee: {employee}")
        print(f"Amount: ${amount:,.2f}")
        print(f"Category: {category}")
        print(f"Description: {expense['description']}")
        
        # Get employee details
        employee_data = self.query_database("employees", "name = ?", (employee,))
        if employee_data:
            employee_limit = employee_data[0]['expense_limit']
            print(f"Employee expense limit: ${employee_limit:,.2f}")
            
            if amount > employee_limit:
                print("❌ Amount exceeds employee limit!")
                return {
                    "status": "rejected",
                    "reason": f"Amount ${amount:,.2f} exceeds employee limit of ${employee_limit:,.2f}",
                    "action": "notify_employee_and_manager"
                }
        
        # Apply business rules
        rules = self.get_business_rules("expense")
        
        for rule in rules:
            conditions = json.loads(rule['conditions'])
            actions = json.loads(rule['actions'])
            
            if 'amount_under' in conditions and amount < conditions['amount_under']:
                if 'category_allowed' in conditions:
                    if category in conditions['category_allowed']:
                        print(f"✅ Auto-approved under ${conditions['amount_under']} rule")
                        self.update_expense_status(expense_id, "approved")
                        return {
                            "status": "approved",
                            "rule": rule['rule_name'],
                            "action": actions['action'],
                            "notifications": actions['notify']
                        }
            
            elif 'amount_between' in conditions:
                min_amount, max_amount = conditions['amount_between']
                if min_amount <= amount <= max_amount:
                    print(f"⏳ Requires manager approval (${min_amount}-${max_amount} range)")
                    return {
                        "status": "pending_manager_approval",
                        "rule": rule['rule_name'],
                        "action": actions['action'],
                        "notifications": actions['notify']
                    }
            
            elif 'amount_over' in conditions and amount > conditions['amount_over']:
                print(f"⏳ Requires executive approval (over ${conditions['amount_over']})")
                return {
                    "status": "pending_executive_approval",
                    "rule": rule['rule_name'],
                    "action": actions['action'],
                    "notifications": actions['notify']
                }
        
        return {"status": "manual_review", "message": "No matching rules found"}
    
    def update_expense_status(self, expense_id: int, status: str):
        """Update expense status in database"""
        self.db.execute_query(
            "UPDATE expenses SET status = ? WHERE id = ?",
            (status, expense_id)
        )
    
    def handle_customer_inquiry(self, inquiry_id: int) -> Dict[str, Any]:
        """Handle customer inquiry with AI assistance"""
        print(f"\n📞 Processing Customer Inquiry #{inquiry_id}")
        
        # Get inquiry details
        inquiry_data = self.query_database("customers", "id = ?", (inquiry_id,))
        if not inquiry_data:
            return {"status": "error", "message": "Inquiry not found"}
        
        inquiry = inquiry_data[0]
        customer = inquiry['customer_name']
        inquiry_type = inquiry['inquiry_type']
        priority = inquiry['priority']
        description = inquiry['description']
        
        print(f"Customer: {customer}")
        print(f"Type: {inquiry_type}")
        print(f"Priority: {priority}")
        print(f"Description: {description}")
        
        # Generate AI response based on inquiry type
        ai_response = self.generate_customer_response(inquiry)
        
        print(f"\n🤖 AI-Generated Response:")
        print("-" * 40)
        print(ai_response)
        
        # Apply business rules for routing
        if priority == "high":
            return {
                "status": "escalated",
                "ai_response": ai_response,
                "action": "immediate_assignment",
                "routing": "senior_agent",
                "notifications": ["manager", "senior_agent"]
            }
        elif inquiry_type == "technical":
            return {
                "status": "routed",
                "ai_response": ai_response,
                "action": "route_to_technical",
                "routing": "technical_support",
                "estimated_resolution": "2-4 hours"
            }
        else:
            return {
                "status": "handled",
                "ai_response": ai_response,
                "action": "standard_response",
                "follow_up_required": True
            }
    
    def generate_customer_response(self, inquiry: Dict) -> str:
        """Generate AI response for customer inquiry"""
        prompt = f"""You are a helpful customer service AI agent. Generate a professional response to this customer inquiry:

Customer: {inquiry['customer_name']}
Inquiry Type: {inquiry['inquiry_type']}
Priority: {inquiry['priority']}
Description: {inquiry['description']}

Provide a helpful, professional response that addresses their concern. Keep it concise but comprehensive."""
        
        try:
            response = ollama.chat(model=self.model_name, messages=[
                {'role': 'user', 'content': prompt}
            ])
            return response['message']['content']
        except Exception as e:
            return f"I understand your concern about {inquiry['description']}. A specialist will review this shortly and provide a detailed response."
    
    def calculate_department_expenses(self, department: str) -> Dict[str, float]:
        """Calculate total expenses by department"""
        print(f"\n📊 Calculating expenses for {department} department")
        
        # Get employees in department
        employees = self.query_database("employees", "department = ?", (department,))
        employee_names = [emp['name'] for emp in employees]
        
        if not employee_names:
            return {"total": 0.0, "count": 0}
        
        # Get expenses for these employees
        placeholders = ','.join(['?' for _ in employee_names])
        expenses = self.query_database(
            "expenses", 
            f"employee_name IN ({placeholders})",
            tuple(employee_names)
        )
        
        total = sum(exp['amount'] for exp in expenses)
        count = len(expenses)
        
        print(f"Total expenses: ${total:,.2f}")
        print(f"Number of expenses: {count}")
        print(f"Average expense: ${total/count:,.2f}" if count > 0 else "Average: $0.00")
        
        return {
            "total": total,
            "count": count,
            "average": total/count if count > 0 else 0,
            "employees": len(employee_names)
        }
    
    def run_demo_scenarios(self):
        """Run demonstration scenarios"""
        print("🤖 AI BUSINESS AGENT DEMO")
        print("="*60)
        print("This agent can query databases, perform calculations, and make business decisions")
        print("="*60)
        
        # Scenario 1: Expense Processing
        print("\n🏢 SCENARIO 1: AUTOMATED EXPENSE PROCESSING")
        print("-"*50)
        
        expense_ids = [1, 2, 3, 4]  # Process different expense amounts
        for expense_id in expense_ids:
            result = self.process_expense_request(expense_id)
            print(f"Result: {result['status']}")
            if 'reason' in result:
                print(f"Reason: {result['reason']}")
            print("-" * 30)
            input("Press Enter to continue...")
        
        # Scenario 2: Customer Inquiry Handling
        print("\n📞 SCENARIO 2: INTELLIGENT CUSTOMER SUPPORT")
        print("-"*50)
        
        inquiry_ids = [1, 2, 3]
        for inquiry_id in inquiry_ids:
            result = self.handle_customer_inquiry(inquiry_id)
            print(f"Status: {result['status']}")
            if 'routing' in result:
                print(f"Routed to: {result['routing']}")
            print("-" * 30)
            input("Press Enter to continue...")
        
        # Scenario 3: Business Analytics
        print("\n📊 SCENARIO 3: DEPARTMENT EXPENSE ANALYSIS")
        print("-"*50)
        
        departments = ["Sales", "Engineering", "Marketing"]
        for dept in departments:
            self.calculate_department_expenses(dept)
            print("-" * 30)
            input("Press Enter to continue...")
        
        print("\n🎉 DEMO COMPLETE!")
        print("="*60)
        print("In 10 minutes, we've built an AI agent that can:")
        print("✅ Process expense requests automatically")
        print("✅ Route customer inquiries intelligently") 
        print("✅ Perform business calculations")
        print("✅ Make decisions based on business rules")
        print("✅ Query databases and analyze data")
        print("\nImagine what you can build in 3 days! 🚀")
        print("="*60)

def main():
    """Main demo function"""
    print("Starting AI Business Agent Demo...")
    
    agent = BusinessAgent()
    agent.run_demo_scenarios()

if __name__ == "__main__":
    main()
