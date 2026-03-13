from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import uuid

app = Flask(__name__)
CORS(app)

# In-memory store
complaints_db = [
    {
        "id": "CV-2024-007",
        "title": "Wi-Fi not working in Hostel Block D",
        "student_name": "Alex Johnson",
        "roll_no": "CS2021047",
        "department": "IT Department",
        "category": "IT & Tech",
        "priority": "high",
        "status": "in-progress",
        "description": "The Wi-Fi has been completely non-functional in Hostel Block D since December 10th.",
        "location": "Hostel Block D",
        "date_submitted": "2024-12-12",
        "response": "IT team visited. Replacement router ordered. Resolution by Dec 15.",
        "response_by": "IT Department"
    },
    {
        "id": "CV-2024-006",
        "title": "Canteen food quality degraded significantly",
        "student_name": "Priya Singh",
        "roll_no": "ME2022013",
        "department": "Administration",
        "category": "Canteen",
        "priority": "medium",
        "status": "pending",
        "description": "Food quality severely degraded over two weeks with food poisoning reports.",
        "location": "Main Canteen",
        "date_submitted": "2024-12-10",
        "response": None,
        "response_by": None
    },
    {
        "id": "CV-2024-005",
        "title": "Professor absent for 3 consecutive classes",
        "student_name": "Rahul Nair",
        "roll_no": "CS2021034",
        "department": "CS Department",
        "category": "Academic",
        "priority": "high",
        "status": "in-progress",
        "description": "Prof. Sharma absent from CS301 for 3 weeks without substitute.",
        "location": "Block A, Room 204",
        "date_submitted": "2024-12-08",
        "response": "Substitute faculty Dr. Vinay assigned starting Dec 14.",
        "response_by": "HOD Computer Science"
    },
    {
        "id": "CV-2024-004",
        "title": "Sports equipment damaged in gymnasium",
        "student_name": "Ananya Rao",
        "roll_no": "EC2022008",
        "department": "Sports Dept.",
        "category": "Facilities",
        "priority": "low",
        "status": "resolved",
        "description": "Multiple treadmills broken with one dangerous sharp edge machine.",
        "location": "Gymnasium, Block C",
        "date_submitted": "2024-12-05",
        "response": "All equipment repaired. Dangerous machine replaced.",
        "response_by": "Sports Department"
    },
]

# ─── ROUTES ────────────────────────────────────────

@app.route("/api/complaints", methods=["GET"])
def get_complaints():
    status = request.args.get("status")
    category = request.args.get("category")
    priority = request.args.get("priority")
    student = request.args.get("student")

    result = list(complaints_db)

    if status and status != "all":
        result = [c for c in result if c["status"] == status]
    if category and category != "all":
        result = [c for c in result if c["category"] == category]
    if priority and priority != "all":
        result = [c for c in result if c["priority"] == priority]
    if student:
        result = [c for c in result if student.lower() in c["student_name"].lower() or student in c["roll_no"]]

    return jsonify({
        "complaints": result,
        "total": len(result),
        "stats": _get_stats()
    })


@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    data = request.get_json()

    required = ["title", "category"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"'{field}' is required"}), 400

    year = datetime.now().year
    seq = len(complaints_db) + 1
    complaint_id = f"CV-{year}-{str(seq).zfill(3)}"

    complaint = {
        "id": complaint_id,
        "title": data["title"],
        "student_name": data.get("student_name", "Unknown"),
        "roll_no": data.get("roll_no", "—"),
        "department": _route_department(data.get("category", "Other")),
        "category": data.get("category", "Other"),
        "priority": data.get("priority", "medium"),
        "status": "pending",
        "description": data.get("description", ""),
        "location": data.get("location", ""),
        "date_submitted": datetime.now().strftime("%Y-%m-%d"),
        "response": None,
        "response_by": None,
    }

    complaints_db.append(complaint)
    return jsonify({"id": complaint_id, "complaint": complaint}), 201


@app.route("/api/complaints/<complaint_id>", methods=["GET"])
def get_complaint(complaint_id):
    c = next((x for x in complaints_db if x["id"] == complaint_id), None)
    if not c:
        return jsonify({"error": "Not found"}), 404
    return jsonify(c)


@app.route("/api/complaints/<complaint_id>", methods=["PATCH"])
def update_complaint(complaint_id):
    c = next((x for x in complaints_db if x["id"] == complaint_id), None)
    if not c:
        return jsonify({"error": "Not found"}), 404

    data = request.get_json()
    allowed = ["status", "priority", "response", "response_by", "department"]

    for key in allowed:
        if key in data:
            c[key] = data[key]

    return jsonify(c)


@app.route("/api/complaints/<complaint_id>", methods=["DELETE"])
def delete_complaint(complaint_id):
    global complaints_db
    original_len = len(complaints_db)
    complaints_db = [x for x in complaints_db if x["id"] != complaint_id]
    if len(complaints_db) == original_len:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"deleted": complaint_id})


@app.route("/api/stats", methods=["GET"])
def get_stats():
    return jsonify(_get_stats())


@app.route("/api/search", methods=["GET"])
def search():
    q = request.args.get("q", "").lower()
    result = [c for c in complaints_db if
              q in c["title"].lower() or
              q in c["id"].lower() or
              q in c["student_name"].lower() or
              q in c["category"].lower()]
    return jsonify({"results": result, "count": len(result)})


# ─── HELPERS ───────────────────────────────────────

def _get_stats():
    total = len(complaints_db)
    by_status = {}
    by_category = {}
    by_priority = {}

    for c in complaints_db:
        by_status[c["status"]] = by_status.get(c["status"], 0) + 1
        by_category[c["category"]] = by_category.get(c["category"], 0) + 1
        by_priority[c["priority"]] = by_priority.get(c["priority"], 0) + 1

    resolved = by_status.get("resolved", 0)
    resolution_rate = round(resolved / total * 100) if total > 0 else 0

    return {
        "total": total,
        "by_status": by_status,
        "by_category": by_category,
        "by_priority": by_priority,
        "resolution_rate": resolution_rate,
    }


def _route_department(category):
    mapping = {
        "Academic": "Academic Affairs",
        "Infrastructure": "Maintenance",
        "Canteen": "Administration",
        "Hostel": "Hostel Management",
        "Facilities": "Sports Dept.",
        "Administration": "Admin Office",
        "IT & Tech": "IT Department",
        "Safety": "Security Office",
    }
    return mapping.get(category, "Administration")


if __name__ == "__main__":
    print("🎓 CampusVoice API running at http://localhost:5000")
    print("   Endpoints:")
    print("   GET    /api/complaints       — list all (filter: status, category, priority)")
    print("   POST   /api/complaints       — submit new complaint")
    print("   GET    /api/complaints/:id   — get single complaint")
    print("   PATCH  /api/complaints/:id   — update status / add response")
    print("   DELETE /api/complaints/:id   — delete complaint")
    print("   GET    /api/stats            — dashboard statistics")
    print("   GET    /api/search?q=…       — search complaints")
    app.run(debug=True, port=5000)
