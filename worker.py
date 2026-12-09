
import os
import json
import time
import socket

import redis
from groq import Groq


# --------------------------------------------------
# 1. REDIS CONNECTION
# --------------------------------------------------

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://redis:6379/0"
)

r = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=15,
    health_check_interval=30
)


# --------------------------------------------------
# 2. WORKER CONFIGURATION
# --------------------------------------------------

INSTANCE_ID = os.getenv(
    "INSTANCE_ID",
    socket.gethostname()
)

MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


# --------------------------------------------------
# 3. GROQ CLIENT
# --------------------------------------------------

client = Groq(
    api_key=os.environ["GROQ_API_KEY"]
)


# --------------------------------------------------
# 4. POLICY RETRIEVAL
# --------------------------------------------------

def retrieve_policy(issue):

    with open("policies.txt", "r", encoding="utf-8") as file:
        policies = file.read()

    keywords = {
        "missing": ["missing", "item", "delivered"],
        "delay": ["delay", "late", "delivery"],
        "payment": ["payment", "deducted", "failed"],
        "refund": ["refund", "money", "reversal"]
    }

    issue_lower = issue.lower()

    selected = []

    for section, words in keywords.items():

        if any(word in issue_lower for word in words):
            selected.append(section)

    # Simple policy retrieval for demonstration.
    # Currently returns the complete policy document.
    if not selected:
        return policies

    return policies


# --------------------------------------------------
# 5. PROCESS CUSTOMER COMPLAINT
# --------------------------------------------------

def process_complaint(job):

    job_id = job["job_id"]

    try:

        r.hset(
            f"job:{job_id}",
            "status",
            "processing"
        )

        policy = retrieve_policy(job["issue"])

        prompt = f"""
You are QuickKart's customer support assistant.

Investigate the following complaint.

Order ID: {job['order_id']}

Customer complaint:
{job['issue']}

Company policies:
{policy}

Instructions:

1. Explain the likely issue.
2. Recommend the next investigation step.
3. Recommend a resolution based on the policy.
4. Do not invent order information.
5. Never claim that a refund has been processed.
6. Refund approval requires a human.
7. If information is insufficient, request verification.

Return a concise recommendation for the support agent.
Use 3-4 bullet points.
"""

        # Call Groq API

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=250
        )

        answer = response.choices[0].message.content or (
            "No recommendation was generated. Human review required."
        )

        # Basic output guardrail

        prohibited_claims = [
            "your refund has been processed",
            "your money has been refunded",
            "refund has been issued"
        ]

        if any(
            phrase in answer.lower()
            for phrase in prohibited_claims
        ):

            answer = (
                "The AI response requires human review. "
                "No refund has been processed."
            )

        # Save successful result in Redis

        r.hset(
            f"job:{job_id}",
            mapping={
                "status": "completed",
                "result": answer,
                "worker": INSTANCE_ID
            }
        )

        print(
            f"{INSTANCE_ID} successfully processed {job_id}"
        )

    except Exception as error:

        print(
            f"Error processing job {job_id}: {error}"
        )

        # Attempt to update job status.
        # Redis itself may be unavailable.

        try:

            r.hset(
                f"job:{job_id}",
                mapping={
                    "status": "failed",
                    "error": str(error)
                }
            )

        except redis.exceptions.RedisError as redis_error:

            print(
                f"Could not update job status in Redis: {redis_error}"
            )


# --------------------------------------------------
# 6. MAIN WORKER LOOP
# --------------------------------------------------

print(
    f"Starting QuickKart AI Worker: {INSTANCE_ID}"
)

while True:

    try:

        # Wait for a complaint in Redis queue

        job = r.blpop(
            "complaints",
            timeout=5
        )

        if job:

            try:

                complaint = json.loads(job[1])

                process_complaint(complaint)

            except json.JSONDecodeError as error:

                print(
                    f"Invalid complaint JSON: {error}"
                )

            except Exception as error:

                print(
                    f"Job processing error: {error}"
                )

        # If queue is empty, BLPOP returns None.
        # This is normal and not an error.

    except redis.exceptions.TimeoutError as error:

        print(
            f"Redis read timeout: {error}. Retrying..."
        )

        time.sleep(2)

    except redis.exceptions.ConnectionError as error:

        print(
            f"Redis connection lost: {error}. Retrying..."
        )

        time.sleep(3)

    except redis.exceptions.RedisError as error:

        print(
            f"Redis error: {error}. Retrying..."
        )

        time.sleep(3)

    except Exception as error:

        print(
            f"Unexpected worker error: {error}"
        )

        time.sleep(2)
