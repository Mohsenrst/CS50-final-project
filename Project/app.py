import sqlite3
import os
from flask import Flask, render_template, request, redirect, url_for, g, flash

app = Flask(__name__)
# A secret key >> flash messages
app.config['SECRET_KEY'] = 'pci-lite-secure-key'
# Database path
DATABASE = 'pci_lite.db'

# --- multilingual constants ---
# Distress types:
DISTRESS_OPTIONS_MAP = {
    "ترک طولی": "Longitudinal Crack (ترک طولی)",
    "ترک عرضی": "Transverse Crack (ترک عرضی)",
    "ترک بلوکی": "Block Crack (ترک بلوکی)",
    "ترک های خستگی": "Fatigue Cracks (ترک های خستگی)",
    "ترک انعکاسی": "Reflection Crack (ترک انعکاسی)",
    "چاله": "Pothole (چاله)",
    "شیارشدگی": "Rutting (شیارشدگی)",
}

# Severity levels:
SEVERITY_OPTIONS_MAP = {
    "پایین": "Low (پایین)",
    "متوسط": "Medium (متوسط)",
    "بالا": "High (بالا)",
}

# Initial recommended action for new segments/empty PCI
INITIAL_RECOMMENDED_ACTION = "No Action (بدون اقدام)"

# --- Database Connection Management Functions ---
def get_db():
    """Connects to the database and returns the connection object."""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row # Allows access to columns by name
    return db

@app.teardown_appcontext
def close_connection(exception):
    """Closes the database connection at the end of the request"""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """Creates database tables based on the schema.sql file"""
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

# ---  PCI calculation logic (with density and new units) ---

def calculate_pci_lite(segment_id):
    """
    Calculates the simplified Pavement Condition Index (PCI Lite) for a segment,
    introducing Distress Density based on Segment Area.
    """
    db = get_db()
    cursor = db.cursor()

    # get segment area for density
    segment_info = db.execute("SELECT area FROM segments WHERE id = ?", (segment_id,)).fetchone()

    # use 1.0 for safety but the assumption is 'area' is correctly calculated from start/end km and width

    segment_area = segment_info['area'] if segment_info and segment_info['area'] and segment_info['area'] > 0 else 1.0

    # Define simple weights for deduction based on DENSITY and UNIT.

    # SCALED UP WEIGHTS SIGNIFICANTLY to ensure PCI drops visibly........ the complete the deduction
    distress_weights = {
        # Linear Distress Weights (m/m^2)
        ('پایین', 'm'): 500.0,
        ('متوسط', 'm'): 2500.0,
        ('بالا', 'm'): 7500.0,

        # Area Distress Weights (m^2/m^2 - i.e., proportion of area)
        ('پایین', 'm2'): 500000.0,
        ('متوسط', 'm2'): 1000000.0,
        ('بالا', 'm2'): 1500000.0,

        # Count Distress Weights (count/m^2)
        ('پایین', 'count'): 5000.0,
        ('متوسط', 'count'): 15000.0,
        ('بالا', 'count'): 35000.0,

        # Depth/Width Distress Weights (mm/m^2)
        ('پایین', 'mm'): 10.0,
        ('متوسط', 'mm'): 50.0,
        ('بالا', 'mm'): 150.0,
    }

    # Retrieve recorded distresses
    query = "SELECT distress_type, severity, quantity, unit FROM distresses WHERE segment_id = ?"
    cursor.execute(query, (segment_id,))
    distresses = cursor.fetchall()

    total_deduction_points = 0.0

    # Calculate deduction based on density
    for dist in distresses:
        unit_lower = dist['unit'].lower()
        key = (dist['severity'], unit_lower)
        weight = distress_weights.get(key, 0)

        # Calculate Distress Density (Quantity / Segment Area)
        distress_density = dist['quantity'] / segment_area

        # Deduction = Density * Weight Factor
        deduction = distress_density * weight
        total_deduction_points += deduction

    # PCI calculation remains the same
    pci = max(0, 100 - min(100, total_deduction_points))

    if pci > 70:
        action = "No Action (بدون اقدام)"
    elif pci > 40:
        action = "Minor/Preventive Maintenance (تعمیر جزئی/پیشگیرانه)"
    else:
        action = "Overlay/Major Rehabilitation (روکش/بازسازی اساسی)"

    return pci, action

def update_segment_pci(segment_id):
    """Calculates PCI and updates it in the segments table"""
    pci, action = calculate_pci_lite(segment_id)
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE segments SET last_pci = ?, recommended_action = ? WHERE id = ?",
        (pci, action, segment_id)
    )
    db.commit()
    return pci, action

# --- Routes ---

@app.route("/")
def index():
    """Home page: Displays the list of road segments and their PCI status (filtered by Tehran)"""
    db = get_db()
    segments = db.execute("SELECT * FROM segments WHERE city LIKE 'تهران%' ORDER BY name").fetchall()

    avg_pci = None
    if segments:
        pci_values = [s['last_pci'] for s in segments if s['last_pci'] is not None]
        if pci_values:
            avg_pci = sum(pci_values) / len(pci_values)

    avg_pci = round(avg_pci, 1) if avg_pci is not None else 0.0

    return render_template("index.html", segments=segments, avg_pci=avg_pci)

@app.route("/delete_segment/<int:segment_id>", methods=["POST"])
def delete_segment(segment_id):
    """Deletes a road segment along with all associated distresses and actions"""
    db = get_db()
    try:
        db.execute("DELETE FROM distresses WHERE segment_id = ?", (segment_id,))
        db.execute("DELETE FROM actions WHERE segment_id = ?", (segment_id,))
        db.execute("DELETE FROM segments WHERE id = ?", (segment_id,))
        db.commit()
        flash("✅ Road segment and all related data successfully deleted.", 'success')
    except Exception as e:
        flash(f"❌ Error deleting road segment: {e}", 'error')

    return redirect(url_for("index"))

@app.route("/add_segment", methods=["GET", "POST"])
def add_segment():
    """Adds a new road segment"""
    if request.method == "POST":
        db = get_db()

        province = 'تهران'
        city = 'تهران'

        try:
            street = request.form.get("street")
            road_type = request.form.get("road_type")
            survey_date = request.form.get("survey_date") or 'Unknown'
            start_km = float(request.form.get("start_km"))
            end_km = float(request.form.get("end_km"))
            width = float(request.form.get("width"))

            if not street or not road_type:
                 flash("❌ Error: Road type and street name fields are mandatory.", 'error')
                 return redirect(url_for("add_segment"))

            length = (end_km - start_km) * 1000
            area = length * width

            if length <= 0 or width <= 0 or start_km >= end_km:
                flash("❌ Error: Length and width must be positive, and end kilometer must be greater than start.", 'error')
                return redirect(url_for("add_segment"))

            segment_name = f"{road_type} - {street}"

            cursor = db.cursor()
            cursor.execute(
                """INSERT INTO segments (name, province, city, street, road_type, start_km, end_km, length, width, area, last_pci, last_survey_date, recommended_action)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (segment_name, province, city, street, road_type, start_km, end_km, length, width, area, 100.0, survey_date, INITIAL_RECOMMENDED_ACTION)
            )
            db.commit()
            flash(f"✅ Road segment '{segment_name}' with area {area} m² successfully registered.", 'success') # Added area to flash for debugging
            return redirect(url_for("index"))

        except ValueError:
            flash("❌ Error: Please enter kilometer and width values correctly (numbers).", 'error')
            return redirect(url_for("add_segment"))
        except Exception as e:
            flash(f"❌ Database error: {e}", 'error')
            return redirect(url_for("add_segment"))

    return render_template("add_segment.html")

@app.route("/segment_details/<int:segment_id>")
def segment_details(segment_id):
    """Displays the details of a road segment and recorded distresses"""
    db = get_db()
    segment = db.execute("SELECT * FROM segments WHERE id = ?", (segment_id,)).fetchone()
    if not segment:
        flash("❌ Road segment not found.", 'error')
        return redirect(url_for("index"))

    distresses = db.execute("SELECT * FROM distresses WHERE segment_id = ? ORDER BY survey_date DESC", (segment_id,)).fetchall()

    update_segment_pci(segment_id)
    segment = db.execute("SELECT * FROM segments WHERE id = ?", (segment_id,)).fetchone()

    # Pass the maps for display translation
    return render_template("details.html", segment=segment, distresses=distresses,
                           pci=segment['last_pci'], action=segment['recommended_action'],
                           distress_map=DISTRESS_OPTIONS_MAP, severity_map=SEVERITY_OPTIONS_MAP)

@app.route("/add_distress/<int:segment_id>", methods=["GET", "POST"])
def add_distress(segment_id):
    """Form to record new distress, storing Farsi keys but displaying English/Farsi options"""
    db = get_db()
    segment = db.execute("SELECT * FROM segments WHERE id = ?", (segment_id,)).fetchone()
    if not segment:
        flash("❌ Road segment not found.", 'error')
        return redirect(url_for("index"))

    # Pass the values from the MAPs
    distress_options = DISTRESS_OPTIONS_MAP
    severity_options = SEVERITY_OPTIONS_MAP
    # UPDATED: Added m2 and mm for area and depth measurements
    unit_options = ["m", "count", "m2", "mm"]

    if request.method == "POST":
        # We assume the form returns the Farsi keys (e.g., "ترک طولی", "بالا")
        distress_type = request.form.get("distress_type")
        severity = request.form.get("severity")
        quantity = request.form.get("quantity")
        unit = request.form.get("unit")
        survey_date = request.form.get("survey_date") or 'Unknown Date'
        distress_km = request.form.get("distress_km")

        try:
            quantity = float(quantity)
            distress_km = float(distress_km)

            if quantity <= 0: raise ValueError("Distress quantity must be positive.")

            if distress_km < segment['start_km'] or distress_km > segment['end_km']:
                 flash(f"❌ Error: Distress kilometer ({distress_km} Km) must be between {segment['start_km']} and {segment['end_km']} kilometers of the road segment.", 'error')
                 return redirect(url_for("add_distress", segment_id=segment_id))

            db.execute(
                "INSERT INTO distresses (segment_id, distress_type, severity, quantity, unit, survey_date, distress_km) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (segment_id, distress_type, severity, quantity, unit, survey_date, distress_km)
            )
            db.commit()

            update_segment_pci(segment_id)
            db.execute(
                "UPDATE segments SET last_survey_date = ? WHERE id = ?",
                (survey_date, segment_id)
            )
            db.commit()

            flash("✅ Distress successfully recorded and PCI updated.", 'success')
            return redirect(url_for("segment_details", segment_id=segment_id))

        except ValueError:
            flash("❌ Error: Please enter distress quantity and kilometer values correctly (numbers).", 'error')
        except Exception as e:
            flash(f"❌ Database error while recording distress: {e}", 'error')

    return render_template("add_distress.html", segment=segment, segment_id=segment_id,
                           distress_options=distress_options, severity_options=severity_options,
                           unit_options=unit_options)

@app.route("/delete_distress/<int:distress_id>", methods=["POST"])
def delete_distress(distress_id):
    """Deletes a distress and recalculates the PCI of the associated segment"""
    db = get_db()
    try:
        distress = db.execute("SELECT segment_id FROM distresses WHERE id = ?", (distress_id,)).fetchone()
        if not distress:
            flash("❌ Distress not found.", 'error')
            return redirect(request.referrer or url_for("index"))

        segment_id = distress['segment_id']

        db.execute("DELETE FROM distresses WHERE id = ?", (distress_id,))
        db.commit()

        update_segment_pci(segment_id)

        flash("✅ Distress successfully deleted and segment PCI updated.", 'success')
        return redirect(url_for("segment_details", segment_id=segment_id))

    except Exception as e:
        flash(f"❌ Error deleting distress: {e}", 'error')
        return redirect(request.referrer or url_for("index"))

@app.route("/actions/<int:segment_id>")
def actions_list(segment_id):
    """Displays the list of recorded actions for a road segment"""
    db = get_db()
    segment = db.execute("SELECT * FROM segments WHERE id = ?", (segment_id,)).fetchone()
    if not segment:
        flash("❌ Road segment not found.", 'error')
        return redirect(url_for("index"))

    actions = db.execute("SELECT * FROM actions WHERE segment_id = ? ORDER BY action_date DESC", (segment_id,)).fetchall()

    return render_template("actions.html", segment=segment, segment_id=segment_id, actions=actions)


@app.route("/add_action/<int:segment_id>", methods=["GET", "POST"])
def add_action(segment_id):
    """Form to record a new action"""
    db = get_db()
    segment = db.execute("SELECT name, id FROM segments WHERE id = ?", (segment_id,)).fetchone()
    if not segment:
        flash("❌ Road segment not found.", 'error')
        return redirect(url_for("index"))

    if request.method == "POST":
        action_date = request.form.get("action_date")
        action_description = request.form.get("action_description")

        if not action_date or not action_description:
            flash("❌ Error: Action date and description cannot be empty.", 'error')
            return redirect(url_for("add_action", segment_id=segment_id))

        try:
            db.execute(
                "INSERT INTO actions (segment_id, action_date, action_description) VALUES (?, ?, ?)",
                (segment_id, action_date, action_description)
            )
            db.commit()
            flash("✅ Action successfully recorded.", 'success')
            return redirect(url_for("actions_list", segment_id=segment_id))
        except Exception as e:
            flash(f"❌ Database error while recording action: {e}", 'error')

    return render_template("add_action.html", segment=segment, segment_id=segment_id)


# --- Run Application ---
if not os.path.exists(DATABASE):
    if not os.path.exists('schema.sql'):
        print("Error: schema.sql file not found. Cannot initialize the database.")
    else:
        init_db()

if __name__ == "__main__":
    app.run(debug=True)
