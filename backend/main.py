import boto3
import json
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

app = FastAPI(title="Cloud Cost Detective", root_path="/prod")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

REGION = "ap-south-1"
TABLE_NAME = "cost-detective"

dynamodb = boto3.resource("dynamodb", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)


def get_cost_data():
    ce = boto3.client("ce", region_name="us-east-1")
    end = datetime.today().strftime("%Y-%m-%d")
    start = (datetime.today() - timedelta(days=30)).strftime("%Y-%m-%d")

    response = ce.get_cost_and_usage(
        TimePeriod={"Start": start, "End": end},
        Granularity="MONTHLY",
        Metrics=["UnblendedCost"],
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
    )
    return response["ResultsByTime"]


@app.get("/")
def health():
    return {"status": "Cloud Cost Detective is running"}


@app.get("/api/costs/summary")
def cost_summary():
    try:
        cache = table.get_item(Key={"pk": "CACHE", "sk": "cost_summary"})
        if "Item" in cache:
            cached_at = datetime.fromisoformat(cache["Item"]["cached_at"])
            if datetime.utcnow() - cached_at < timedelta(hours=6):
                return json.loads(cache["Item"]["data"])

        raw = get_cost_data()
        services = []
        total = 0.0

        for result in raw:
            for group in result["Groups"]:
                name = group["Keys"][0]
                amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
                if amount > 0:
                    services.append({"service": name, "cost": round(amount, 4)})
                    total += amount

        services.sort(key=lambda x: x["cost"], reverse=True)
        payload = {
            "total": round(total, 2),
            "services": services[:10],
            "period": "Last 30 days",
            "currency": "USD"
        }

        table.put_item(Item={
            "pk": "CACHE",
            "sk": "cost_summary",
            "data": json.dumps(payload),
            "cached_at": datetime.utcnow().isoformat()
        })

        return payload

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/costs/anomalies")
def anomalies():
    try:
        ce = boto3.client("ce", region_name="us-east-1")
        today = datetime.today()

        def get_period(days_ago_start, days_ago_end):
            start = (today - timedelta(days=days_ago_start)).strftime("%Y-%m-%d")
            end = (today - timedelta(days=days_ago_end)).strftime("%Y-%m-%d")
            r = ce.get_cost_and_usage(
                TimePeriod={"Start": start, "End": end},
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
            )
            totals = {}
            for result in r["ResultsByTime"]:
                for group in result["Groups"]:
                    svc = group["Keys"][0]
                    amt = float(group["Metrics"]["UnblendedCost"]["Amount"])
                    totals[svc] = totals.get(svc, 0) + amt
            return totals

        recent = get_period(7, 0)
        prior = get_period(14, 7)

        spikes = []
        for svc, amt in recent.items():
            prev = prior.get(svc, 0)
            if prev > 0:
                change = ((amt - prev) / prev) * 100
                if change > 20:
                    spikes.append({
                        "service": svc,
                        "recent": round(amt, 4),
                        "prior": round(prev, 4),
                        "change_pct": round(change, 1)
                    })

        spikes.sort(key=lambda x: x["change_pct"], reverse=True)
        return {"anomalies": spikes}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze")
def analyze():
    try:
        summary = cost_summary()

        prompt = f"""You are a cloud cost detective. Analyze this AWS cost data and provide:
1. Top 3 specific findings about where money is going
2. Top 3 actionable recommendations to reduce cost
3. One sentence executive summary for a director-level audience

Cost data (last 30 days):
Total spend: ${summary['total']}
Top services:
{json.dumps(summary['services'], indent=2)}

Respond in JSON with keys: findings (list), recommendations (list), executive_summary (string)"""

        bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
        response = bedrock.invoke_model(
            modelId="amazon.nova-micro-v1:0",
            body=json.dumps({
                "messages": [
                    {"role": "user", "content": [{"text": prompt}]}
                ]
            })
        )

        result = json.loads(response["body"].read())
        text = result["output"]["message"]["content"][0]["text"]
        analysis = json.loads(text)

        table.put_item(Item={
            "pk": "ANALYSIS",
            "sk": datetime.utcnow().isoformat(),
            "data": json.dumps(analysis)
        })

        return analysis

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


handler = Mangum(app)