Title: Flask PCI Lite
Video URL: https://youtu.be/taVSt_7kkp0

The **Flask PCI Lite: Automated, Density-Based Pavement Condition Index Dashboard** is a full-stack web application developed as a final project to automate the complex process of pavement condition assessment, specifically focusing on road segments within **Tehran**. The project is a practical application of the core programming fundamentals learned in the CS50 curriculum, while simultaneously integrating the specialized engineering criteria defined by the **ASTM D6433 standard**—a methodology you previously executed manually using MicroPAVER software during your Master's studies.

The system's goal is to move beyond simple visual inspection by calculating a **Pavement Condition Index (PCI)** score (a numerical indicator from 0 to 100) for each road segment. This score is then used to generate immediate maintenance recommendations, thereby enabling data-driven prioritization of road repair efforts across the network. The application is designed with a strong emphasis on data integrity, utilizing specialized units of measure to capture accurate distress metrics.

***

## I. Project Architecture and Technology Stack

The application employs a standard, multi-tiered architecture, with distinct responsibilities managed by the backend and the frontend.

### A. Backend Core (Python, Flask, SQLite)

The backend is the server-side intelligence of the system, housed primarily within `app.py`.

* **Python and Flask**: Flask serves as the lightweight web framework, handling all routing (e.g., `/`, `/add_distress/<int:segment_id>`) and controlling the flow of the application. It manages session state, processes incoming form data, and renders the dynamic HTML pages using the Jinja templating engine. The Python environment is essential for executing the mathematical models required for the PCI calculation.
* **SQLite Database**: A local SQLite database (`pci_lite.db`), defined by the `schema.sql` script, provides persistence for all operational data. It stores the three main entities required for the system:
    1.  **`segments`**: Stores static data about road sections (length, width, area, kilometerage boundaries, and the calculated `last_pci` and `recommended_action`).
    2.  **`distresses`**: The core data table, recording specific pavement failures (type, severity, quantity, and unit of measure).
    3.  **`actions`**: Records the history of executed maintenance or repair work (date and description).
* **Database Management Functions**: Utility functions like `get_db()` and `close_connection()` ensure stable and efficient connections to the SQLite file, following best practices for resource management.

### B. Frontend and Interface (HTML, Tailwind CSS, JavaScript)

The frontend is designed to be intuitive, responsive, and bilingual, ensuring accessibility for different users.

* **HTML and Jinja2**: HTML provides the fundamental structure for all views. Jinja2 allows the Python backend to dynamically inject data—such as PCI scores, lists of distresses, or flash messages—into the HTML templates before sending them to the user's browser.
* **Tailwind CSS**: The application uses Tailwind CSS for utility-first styling. This provides a modern, clean, and professional appearance while ensuring the interface is fully **responsive** and functions correctly on both desktop monitors and mobile devices (crucial for field data entry).
* **JavaScript**: JavaScript is utilized for enhancing user interaction on the main dashboard (`index.html`), specifically enabling:
    * **Filtering**: Users can instantaneously filter the segment list by PCI health category (Good, Fair, Poor).
    * **Searching**: Users can search segments by name or kilometerage without reloading the page.

***

## II. Specialized Engineering Features

The project's key achievement lies in implementing engineering concepts necessary for practical PCI calculation, addressing the limitations of simple data collection.

### A. ASTM-Aligned Distress Density Calculation

The system calculates PCI using the principle of **Distress Density**, bridging the gap between basic data entry and the ASTM D6433 standard.

1.  **Segment Area Retrieval**: The `calculate_pci_lite` function first retrieves the total `area` (in $\text{m}^2$) of the road segment, calculated during the segment creation process ($Area = \text{length} \times \text{width}$).
2.  **Density Calculation**: For every recorded distress, the **Distress Density** is calculated using the formula: $$\text{Density} = \frac{\text{Distress Quantity}}{\text{Segment Area}}$$
3.  **Scaled Deduction**: The deduction points are calculated as $\text{Deduction} = \text{Density} \times \text{Weight Factor}$. The `Weight Factor` is an arbitrarily scaled-up value (e.g., in the range of $500$ to $1,500,000$) designed to ensure that even the small decimal values resulting from the Density calculation (e.g., $0.005$) translate into a meaningful reduction in the PCI score, accurately simulating the steep deduction curves found in the official ASTM procedure.

### B. Granular Measurement Units and Distress Catalog

The application enforces data accuracy by providing appropriate measurement units for specific distress types, which is essential for deriving correct density values.

| Distress Type (Farsi/English) | Required Unit | Measurement Focus |
| :--- | :--- | :--- |
| **Fatigue Cracks** (ترک های خستگی) | $\mathbf{m}^2$ (`m2`) | Area of damage (Structural failure). |
| **Rutting** (شیارشدگی) | $\mathbf{mm}$ (`mm`) | Depth of deformation (Functional failure). |
| **Longitudinal/Transverse Cracks** | $\mathbf{m}$ (`m`) | Total linear length of the crack. |
| **Potholes** (چاله) | **count** (`count`) | Number of isolated failures. |

The application uses **Farsi keywords** (e.g., "بالا" for High severity) as the key identifier in the database and the PCI calculation logic, while displaying the user-friendly bilingual description (e.g., "High (بالا)") in the forms and detail pages.

***

## III. Application Pages and User Flow

### 1. The PCI Dashboard (`index.html`)

This is the landing page. It provides a strategic overview, showing the **Tehran Average PCI** and a list of all surveyed road segments. Each segment listing shows its name, PCI score, and a visual health bar. The embedded JavaScript allows users to instantly filter the list to prioritize segments needing attention (e.g., filtering for $\text{PCI} \le 40$).

### 2. Add New Segment (`add_segment.html`)

This form registers a new road section. It requires key dimensional inputs (Start/End $\text{Km}$ and Width) which are used in `app.py` to calculate the segment's total **Length** and **Area** ($\text{m}^2$), ensuring the Area field is ready for the subsequent density calculations.

### 3. Segment Details (`details.html`)

This page displays the latest calculated PCI score, the recommended maintenance action, and the list of all recorded distresses for that specific segment. The table clearly shows the recorded quantity and the appropriate unit ($\text{m}^2$, $\text{mm}$, etc.), alongside the severity level (translated to English/Farsi).

### 4. Record New Distress (`add_distress.html`)

This is the data entry portal. The form enforces the capture of four key pieces of information (Type, Severity, Quantity, and Unit) necessary for the ASTM-based assessment. Upon submission, the backend re-runs `calculate_pci_lite()` for the segment and redirects the user back to the updated `details.html` page, immediately reflecting the new PCI score.

### 5. Actions History (`actions.html` / `add_action.html`)

This module provides an accountability layer by tracking executed maintenance work, fulfilling the management requirement of monitoring long-term road network performance.
