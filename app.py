
import os
import uuid
import json

import redis
from flask import Flask, request, jsonify


app = Flask(__name__)

# Redis connection
r = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://redis:6379/0"),
    decode_responses=True
)

INSTANCE_ID = os.getenv("INSTANCE_ID", "api-1")


# --------------------------------------------------
# QUICKKART CUSTOMER UI
# --------------------------------------------------

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>QuickKart | Customer Support</title>

    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: Arial, sans-serif;
            background: #f5f6f2;
            color: #222;
        }

        header {
            background: #0c831f;
            color: white;
            padding: 18px 7%;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo {
            font-size: 25px;
            font-weight: bold;
        }

        .tagline {
            font-size: 13px;
            margin-top: 4px;
            color: #e2f5e4;
        }

        .header-status {
            font-size: 13px;
            background: #ffffff25;
            padding: 9px 14px;
            border-radius: 20px;
        }

        .container {
            max-width: 1050px;
            margin: 35px auto;
            padding: 0 20px;
        }

        .welcome {
            margin-bottom: 25px;
        }

        .welcome h1 {
            font-size: 27px;
            margin-bottom: 8px;
        }

        .welcome p {
            color: #666;
            line-height: 1.5;
        }

        .layout {
            display: grid;
            grid-template-columns: 1.3fr 0.7fr;
            gap: 22px;
        }

        .card {
            background: white;
            padding: 25px;
            border-radius: 14px;
            box-shadow: 0 2px 12px #0000000b;
        }

        .card h2 {
            font-size: 20px;
            margin-bottom: 20px;
        }

        label {
            display: block;
            font-weight: bold;
            font-size: 14px;
            margin: 17px 0 8px;
        }

        input, select, textarea {
            width: 100%;
            padding: 13px;
            border: 1px solid #ddd;
            border-radius: 8px;
            font-size: 14px;
            background: white;
        }

        textarea {
            resize: vertical;
            min-height: 115px;
        }

        input:focus, select:focus, textarea:focus {
            outline: 2px solid #0c831f;
            border-color: transparent;
        }

        button {
            width: 100%;
            background: #0c831f;
            color: white;
            padding: 14px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: bold;
            margin-top: 20px;
            cursor: pointer;
        }

        button:hover {
            background: #086b19;
        }

        button:disabled {
            background: #999;
            cursor: not-allowed;
        }

        .order-box {
            background: #f5f8f2;
            border: 1px solid #e4ebdf;
            padding: 17px;
            border-radius: 10px;
            margin-bottom: 20px;
        }

        .order-box h3 {
            font-size: 16px;
            margin-bottom: 8px;
        }

        .order-box p {
            color: #666;
            font-size: 13px;
            margin-top: 5px;
        }

        .status-box {
            margin-top: 22px;
            padding: 18px;
            border-radius: 10px;
            background: #f4f7f3;
            display: none;
        }

        .status-box h3 {
            margin-bottom: 12px;
        }

        .status {
            display: inline-block;
            padding: 7px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
            background: #fff0c2;
            color: #875d00;
        }

        .status.completed {
            background: #dff5e2;
            color: #0c831f;
        }

        .status.failed {
            background: #ffe2e2;
            color: #a00000;
        }

        .result {
            margin-top: 16px;
            padding: 15px;
            background: white;
            border-radius: 8px;
            line-height: 1.6;
            font-size: 14px;
            white-space: pre-wrap;
        }

        .result-title {
            font-weight: bold;
            margin-bottom: 8px;
        }

        .info {
            background: #fff9e9;
            border: 1px solid #f2e4bd;
            padding: 15px;
            border-radius: 10px;
            margin-top: 20px;
            font-size: 13px;
            line-height: 1.6;
            color: #715b25;
        }

        .steps {
            margin-top: 20px;
        }

        .step {
            padding: 13px 0;
            border-bottom: 1px solid #eee;
            font-size: 14px;
            line-height: 1.5;
        }

        .step:last-child {
            border-bottom: none;
        }

        .step strong {
            color: #0c831f;
        }

        footer {
            text-align: center;
            padding: 25px;
            color: #888;
            font-size: 12px;
        }

        @media(max-width: 750px) {
            .layout {
                grid-template-columns: 1fr;
            }

            header {
                padding: 16px 20px;
            }

            .header-status {
                display: none;
            }
        }
    </style>
</head>

<body>

<header>
    <div>
        <div class="logo">QuickKart 🛒</div>
        <div class="tagline">
            Your groceries. Your convenience.
        </div>
    </div>

    <div class="header-status">
        AI Customer Support
    </div>
</header>


<div class="container">

    <div class="welcome">
        <h1>How can we help you today?</h1>
        <p>
            Facing an issue with your order?
            Submit your complaint and our AI support
            assistant will investigate it.
        </p>
    </div>


    <div class="layout">

        <!-- COMPLAINT FORM -->

        <div class="card">

            <h2>Raise a complaint</h2>

            <form id="complaintForm">

                <label for="order_id">
                    Order ID
                </label>

                <input
                    type="text"
                    id="order_id"
                    placeholder="Example: QK1001"
                    value="QK1001"
                    maxlength="30"
                    required
                >

                <label for="category">
                    Select complaint category
                </label>

                <select id="category" required>

                    <option value="Missing item">
                        Missing item
                    </option>

                    <option value="Delivery delay">
                        Delivery delay
                    </option>

                    <option value="Payment issue">
                        Payment issue
                    </option>

                    <option value="Refund request">
                        Refund request
                    </option>

                    <option value="Incorrect item">
                        Incorrect item received
                    </option>

                </select>


                <label for="issue">
                    Describe your problem
                </label>

                <textarea
                    id="issue"
                    maxlength="500"
                    placeholder="Describe what happened with your order..."
                    required
                >I ordered five items but received only four. One item is missing.</textarea>


                <button type="submit" id="submitBtn">
                    Submit Complaint
                </button>

            </form>


            <!-- PROCESSING STATUS -->

            <div class="status-box" id="statusBox">

                <h3>Complaint tracking</h3>

                <p>
                    Job ID:
                    <span id="jobId"></span>
                </p>

                <br>

                <span class="status" id="statusBadge">
                    Queued
                </span>

                <div id="resultContainer"></div>

            </div>

        </div>


        <!-- INFORMATION PANEL -->

        <div>

            <div class="card">

                <h2>Order information</h2>

                <div class="order-box">

                    <h3>Sample QuickKart Order</h3>

                    <p>Order ID: QK1001</p>
                    <p>Items: 5</p>
                    <p>Order value: ₹850</p>
                    <p>Delivery status: Delivered</p>

                </div>

                <h3 style="font-size:16px">
                    How our AI support works
                </h3>

                <div class="steps">

                    <div class="step">
                        <strong>01. Submit</strong>
                        <br>
                        Customer submits an order complaint.
                    </div>

                    <div class="step">
                        <strong>02. Queue</strong>
                        <br>
                        API sends the complaint to Redis.
                    </div>

                    <div class="step">
                        <strong>03. Investigate</strong>
                        <br>
                        AI worker checks business policies.
                    </div>

                    <div class="step">
                        <strong>04. Resolve</strong>
                        <br>
                        Groq generates a recommended resolution.
                    </div>

                </div>

            </div>

            <div class="info">
                <strong>AI assistance:</strong>
                This application generates resolution
                recommendations. Actual refunds and
                financial adjustments require human approval.
            </div>

        </div>

    </div>

</div>


<footer>
    QuickKart AI Support Platform |
    Docker Training Project
</footer>


<script>

const form = document.getElementById("complaintForm");
const submitBtn = document.getElementById("submitBtn");

const statusBox = document.getElementById("statusBox");
const statusBadge = document.getElementById("statusBadge");
const resultContainer = document.getElementById("resultContainer");


function showStatus(status) {

    statusBadge.textContent = status;

    statusBadge.className = "status";

    if (status === "completed") {
        statusBadge.classList.add("completed");
    }

    if (status === "failed") {
        statusBadge.classList.add("failed");
    }
}


function showResult(title, message) {

    resultContainer.replaceChildren();

    const titleElement = document.createElement("div");
    titleElement.className = "result-title";
    titleElement.textContent = title;

    const resultElement = document.createElement("div");
    resultElement.className = "result";
    resultElement.textContent = message;

    resultContainer.appendChild(titleElement);
    resultContainer.appendChild(resultElement);
}


async function trackJob(jobId) {

    let attempts = 0;

    while (attempts < 90) {

        attempts++;

        try {

            const response = await fetch(
                `/jobs/${encodeURIComponent(jobId)}`
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Unable to retrieve job");
            }

            showStatus(data.status);

            if (data.status === "completed") {

                showResult(
                    "AI Recommended Resolution",
                    data.result || "No result available."
                );

                submitBtn.disabled = false;
                submitBtn.textContent = "Submit Another Complaint";

                return;
            }

            if (data.status === "failed") {

                showResult(
                    "Processing failed",
                    data.error || "Please contact the support team."
                );

                submitBtn.disabled = false;
                submitBtn.textContent = "Try Again";

                return;
            }

            await new Promise(resolve => setTimeout(resolve, 2000));

        } catch (error) {

            showStatus("failed");

            showResult("Tracking error", error.message);

            submitBtn.disabled = false;
            submitBtn.textContent = "Try Again";

            return;
        }
    }

    showResult(
        "Still processing",
        "The AI worker has not completed the request yet. Please refresh the tracking status later."
    );

    submitBtn.disabled = false;
    submitBtn.textContent = "Submit Another Complaint";
}


form.addEventListener("submit", async function(event) {

    event.preventDefault();

    const orderId = document.getElementById("order_id").value.trim();
    const category = document.getElementById("category").value;
    const issue = document.getElementById("issue").value.trim();

    if (!orderId || !issue) {
        alert("Please provide your order ID and complaint.");
        return;
    }

    const fullIssue = category + ": " + issue;

    submitBtn.disabled = true;
    submitBtn.textContent = "Submitting complaint...";

    statusBox.style.display = "block";
    resultContainer.replaceChildren();

    showStatus("queued");

    try {

        const response = await fetch("/complaints", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                order_id: orderId,
                issue: fullIssue
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to submit complaint");
        }

        document.getElementById("jobId").textContent = data.job_id;

        showStatus(data.status);

        submitBtn.textContent = "AI is investigating...";

        await trackJob(data.job_id);

    } catch (error) {

        showStatus("failed");

        showResult("Submission error", error.message);

        submitBtn.disabled = false;
        submitBtn.textContent = "Try Again";
    }

});


</script>

</body>
</html>
"""


# --------------------------------------------------
# FRONTEND ROUTE
# --------------------------------------------------

@app.get("/")
def home():

    return HTML_PAGE


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    try:
        r.ping()

        return {
            "status": "healthy",
            "instance": INSTANCE_ID
        }

    except redis.RedisError:
        return jsonify({
            "status": "unhealthy",
            "error": "Redis unavailable"
        }), 503


# --------------------------------------------------
# SUBMIT CUSTOMER COMPLAINT
# --------------------------------------------------

@app.post("/complaints")
def create_complaint():

    data = request.get_json(silent=True) or {}

    order_id = str(data.get("order_id", "")).strip()
    issue = str(data.get("issue", "")).strip()

    # Input guardrails

    if not order_id or not issue:

        return jsonify({
            "error": "Order ID and issue are required"
        }), 400

    if len(order_id) > 30:

        return jsonify({
            "error": "Invalid order ID"
        }), 400

    if len(issue) > 500:

        return jsonify({
            "error": "Complaint must not exceed 500 characters"
        }), 400

    job_id = str(uuid.uuid4())

    job = {
        "job_id": job_id,
        "order_id": order_id,
        "issue": issue
    }

    try:

        r.hset(
            f"job:{job_id}",
            mapping={
                "status": "queued",
                "order_id": order_id
            }
        )

        r.lpush(
            "complaints",
            json.dumps(job)
        )

    except redis.RedisError:

        return jsonify({
            "error": "Unable to submit complaint. Queue unavailable."
        }), 503

    return jsonify({
        "message": "Complaint submitted",
        "job_id": job_id,
        "status": "queued",
        "api_instance": INSTANCE_ID
    }), 202


# --------------------------------------------------
# CHECK JOB STATUS
# --------------------------------------------------

@app.get("/jobs/<job_id>")
def get_job(job_id):

    try:

        result = r.hgetall(f"job:{job_id}")

    except redis.RedisError:

        return jsonify({
            "error": "Unable to retrieve job status"
        }), 503

    if not result:

        return jsonify({
            "error": "Job not found"
        }), 404

    return jsonify(result)


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=8000
    )
