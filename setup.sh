#!/usr/bin/env bash

# Create sample documents
python <<'EOF'
import os
from pathlib import Path

# Create sample documents directory
docs_dir = Path('sample_documents')
docs_dir.mkdir(exist_ok=True)

# Create compliance manual
content = '''COMPANY COMPLIANCE MANUAL
Version 2.1 - September 2024

SECTION 3: KEY COMPLIANCE REQUIREMENTS
3.1 Monthly compliance audits by designated officers
3.2 Employee certification within 30 days of hire
3.3 Quarterly reporting to regulatory bodies
2.
Run the setup:
3.
Start the demo:
3.4 Data encryption using AES-256 standards
3.5 Incident reporting within 24 hours

SECTION 4: DATA RETENTION POLICIES
- Customer data: 7 years from last transaction
- Employee records: 10 years post-termination
- Financial records: 7 years
- Security logs: 3 years

SECTION 7: PENALTIES
Level 1: $1,000-$10,000 fines
Level 2: $10,000-$100,000 fines + remediation
Level 3: $100,000+ fines + criminal charges

SECTION 5: TRAINING REQUIREMENTS
- Initial certification: 8 hours
- Annual refresher: 4 hours
- Data handler training: 12 hours
- Security awareness: 1 hour quarterly
'''
with open(docs_dir / 'compliance_manual.txt', 'w') as f:
    f.write(content)

print("Sample documents created!")
EOF

echo "✅ Setup complete!"
echo "🚀 Run: python flask_demo_server.py"
echo "🌐 Then open: http://localhost:5000"
