# AI Cloud Cost Detective

An AI-powered financial investigator for your AWS cloud spending. Instead of
guessing where money goes, you get a clear picture of what is wasting budget
and what to do about it — powered by Amazon Nova Micro via Amazon Bedrock.

This project demonstrates a practical AI + cloud integration — connecting real
AWS cost data to a large language model to produce plain-English findings and
actionable recommendations, deployable in under a day with zero standing costs
when not in use.

---

## What It Does

- Pulls real AWS spend data across all services for the last 30 days
- Detects cost anomalies by comparing this week vs last week per service
- Sends cost data to Amazon Nova Micro (Bedrock) for AI analysis
- Returns structured findings, recommendations, and an executive summary
- Caches Cost Explorer API results for 6 hours to avoid repeated charges
- Protects access with Amazon Cognito authentication

---

## Architecture

```
Browser (S3 static site)
       ↓
Amazon Cognito (auth — JWT token)
       ↓
API Gateway HTTP API
       ↓
AWS Lambda (FastAPI + Mangum)
       ↓
       ├── AWS Cost Explorer API  (spend data, us-east-1)
       ├── Amazon DynamoDB        (cache + analysis history)
       └── Amazon Bedrock         (Nova Micro, us-east-1 — AI analysis)
```

---

## Project Structure

```
ai-cloud-cost-detective/
├── backend/
│   ├── main.py                    # FastAPI app with all API endpoints
│   └── requirements.txt           # Python dependencies
├── frontend/
│   ├── index.html                 # Single-file vanilla JS frontend
│   ├── config.js                  # Your real values — gitignored
│   └── config.example.js          # Safe template — commit this
├── infra/
│   ├── main.tf                    # All AWS infrastructure (Terraform)
│   ├── variables.tf               # Region, account ID, project name
│   ├── outputs.tf                 # API URL, Cognito IDs, frontend URL
│   ├── terraform.tfvars           # Your real account ID — gitignored
│   └── terraform.tfvars.example   # Safe template — commit this
└── README.md
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Vanilla HTML + JS, Chart.js, Amazon Cognito Identity JS |
| Backend | Python 3.11, FastAPI, Mangum |
| Compute | AWS Lambda |
| Database | Amazon DynamoDB (PAY_PER_REQUEST) |
| Auth | Amazon Cognito (User Pool) |
| AI Model | Amazon Bedrock — Amazon Nova Micro (us-east-1) |
| Cost Data | AWS Cost Explorer API |
| Infrastructure | Terraform |
| Hosting | S3 Static Website |

---

## Prerequisites

- AWS CLI configured with an IAM user that has admin access
- Terraform v1.0+ installed
- Python 3.x installed

Verify everything is working:
```bash
aws sts get-caller-identity
terraform --version
python --version
```

---

## First Time Setup

### 1. Clone the repo

```bash
git clone https://github.com/mohammedkhaiserulla-web/ai-cloud-cost-detective.git
cd ai-cloud-cost-detective
```

### 2. Create your tfvars file

```bash
cp infra/terraform.tfvars.example infra/terraform.tfvars
```

Open `infra/terraform.tfvars` and fill in your AWS account ID:
```hcl
account_id = "YOUR_ACCOUNT_ID"
```

Find your account ID by running:
```bash
aws sts get-caller-identity --query Account --output text
```

### 3. Deploy all infrastructure

```bash
cd infra
terraform init
terraform apply -auto-approve
```

This creates everything: DynamoDB table, IAM role, Lambda function,
API Gateway, Cognito user pool + demo user, and S3 bucket.
Takes about 2–3 minutes.

### 4. Note the outputs

At the end of apply you will see:
```
api_url              = "https://xxxx.execute-api.ap-south-1.amazonaws.com/prod"
cognito_client_id    = "xxxxxxxxxxxxxxxxxxxx"
cognito_user_pool_id = "ap-south-1_xxxxxxxxx"
dynamodb_table       = "cost-detective"
frontend_url         = "http://cost-detective-frontend-xxxx.s3-website.ap-south-1.amazonaws.com"
```

Run this any time to see outputs again:
```bash
terraform output
```

### 5. Create your frontend config file

```bash
cp frontend/config.example.js frontend/config.js
```

Open `frontend/config.js` and fill in the 3 values from the Terraform outputs:
```javascript
const COGNITO_USER_POOL_ID = "ap-south-1_xxxxxxxxx";
const COGNITO_CLIENT_ID    = "xxxxxxxxxxxxxxxxxxxx";
const API_BASE             = "https://xxxx.execute-api.ap-south-1.amazonaws.com/prod";
```

### 6. Upload the frontend to S3

```bash
cd ..
aws s3 cp frontend/index.html s3://cost-detective-frontend-YOUR_ACCOUNT_ID/index.html --region ap-south-1
aws s3 cp frontend/config.js s3://cost-detective-frontend-YOUR_ACCOUNT_ID/config.js --region ap-south-1
```

### 7. Open the app

Visit the `frontend_url` from the Terraform outputs in your browser.

**Login credentials:**
- Email: `demo@company.com`
- Password: `Demo1234!`

You will be prompted to set a new password on first login — choose anything
8+ characters. After that use your new password every time.

Once logged in, click **Run Analysis** to see the AI investigation of your
AWS spend.

---

## Updating the Frontend

If you change `index.html` or `config.js`, just re-upload — no Terraform needed:

```bash
aws s3 cp frontend/index.html s3://cost-detective-frontend-YOUR_ACCOUNT_ID/index.html --region ap-south-1
aws s3 cp frontend/config.js s3://cost-detective-frontend-YOUR_ACCOUNT_ID/config.js --region ap-south-1
```

## Updating the Backend

If you change `backend/main.py` or `backend/requirements.txt`:

```bash
cd infra
terraform taint null_resource.pip_install
terraform apply -auto-approve
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/api/costs/summary` | Last 30 days spend by service (cached 6h) |
| GET | `/api/costs/anomalies` | Services with >20% spike vs prior week |
| POST | `/api/analyze` | AI analysis via Amazon Bedrock Nova Micro |

Test from terminal:
```bash
curl https://YOUR_API_URL/prod/
curl https://YOUR_API_URL/prod/api/costs/summary
```

---

## Adding Users

To create additional Cognito users:
```bash
aws cognito-idp admin-create-user \
  --user-pool-id YOUR_USER_POOL_ID \
  --username user@company.com \
  --temporary-password TempPass123! \
  --user-attributes Name=email,Value=user@company.com Name=email_verified,Value=true \
  --region ap-south-1
```

The user will be asked to set a new password on first login.

---

## Cost Estimate

This project is designed to cost essentially nothing at POC scale.

| Service | Cost |
|---------|------|
| Lambda | Free (1M invocations/month always free) |
| DynamoDB | Free (25GB + 25 WCU always free) |
| Cognito | Free (50K MAU always free) |
| API Gateway | Free (1M calls/month free tier) |
| S3 hosting | Free (free tier) |
| Bedrock Nova Micro | $0.000035 per 1K tokens — ~$0.0001 per analysis |
| Cost Explorer API | $0.01 per API call (cached 6h to minimise cost) |

A typical demo session costs under $0.02 total.

---

## Destroying Everything

To tear down all AWS resources when done:

```bash
cd infra
terraform destroy -auto-approve
```

This removes every resource Terraform created — DynamoDB, Cognito, Lambda,
API Gateway, S3 bucket — all deleted. You are not charged for anything
while resources are destroyed.

---

## Re-deploying After Destroy

```bash
cd infra
terraform apply -auto-approve
```

**Important:** Cognito IDs and API Gateway URL change every time you recreate.
After apply, update `frontend/config.js` with the new output values and
re-upload both frontend files:

```bash
cd ..
# Update frontend/config.js with new values from terraform output first
aws s3 cp frontend/index.html s3://cost-detective-frontend-YOUR_ACCOUNT_ID/index.html --region ap-south-1
aws s3 cp frontend/config.js s3://cost-detective-frontend-YOUR_ACCOUNT_ID/config.js --region ap-south-1
```

---

## Gitignore — What Is Never Committed

The following files contain sensitive values and are gitignored:

| File | Why |
|------|-----|
| `infra/terraform.tfvars` | Contains your real AWS account ID |
| `infra/terraform.tfstate` | Contains all resource IDs and outputs |
| `infra/.terraform/` | Provider binaries |
| `infra/lambda.zip` | Built Lambda package |
| `frontend/config.js` | Contains real Cognito IDs and API URL |
| `backend/package/` | Installed Python dependencies |

Use the `.example` versions as templates when setting up on a new machine.

---

## Known Behaviour

**Cost Explorer data** — Cost Explorer takes 24 hours to populate for a new
AWS account. If you see empty results, the account may not have enough billing
history yet.

**Anomalies section empty** — expected if your spend is consistent week over
week. Anomalies only appear when a service spikes more than 20% vs the prior week.

**Bedrock region** — Nova Micro is invoked via `us-east-1` regardless of your
main region. This is normal — Nova Micro is not directly available in all
regions. All other services remain in `ap-south-1`.

**New password on first login** — Cognito forces a password reset on the
demo user's first login. This is expected behaviour. Set any password 8+
characters and use that going forward.

---

## Production Considerations

**Auth** — replace the demo user with proper user management. Cognito supports
Google, Microsoft, and SAML federation for SSO.

**IAM** — the Lambda role uses broad DynamoDB access. In production, scope it
to only the specific table ARN.

**Multi-account** — extend the backend to accept an assumed IAM role ARN,
allowing analysis across multiple AWS accounts from a single deployment.

**Scheduling** — add an EventBridge rule to run the cost summary daily and
store results in DynamoDB so the dashboard loads instantly without hitting
Cost Explorer on every visit.

**Alerting** — add an SNS topic triggered when anomaly spend exceeds a
threshold, sending email or Slack notifications automatically.
