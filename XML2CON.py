import xml.etree.ElementTree as ET
import requests
from collections import defaultdict

# -------------------
# Config
# -------------------
REPORT_FILE = "report.xml"
CONFLUENCE_URL = "https://your-domain.atlassian.net/wiki"
PAGE_ID = "123456789"  # target Confluence page
USERNAME = "your-email@example.com"
API_TOKEN = "your-api-token"

# -------------------
# Parse JUnit XML
# -------------------
tree = ET.parse(REPORT_FILE)
root = tree.getroot()

total = int(root.attrib.get("tests", 0))
failures = int(root.attrib.get("failures", 0))
errors = int(root.attrib.get("errors", 0))
skipped = int(root.attrib.get("skipped", 0))
passed = total - (failures + errors + skipped)

# Collect testcases
rows = []
for tc in root.iter("testcase"):
    name = tc.attrib.get("name")
    classname = tc.attrib.get("classname")
    time = tc.attrib.get("time", "0")
    status = "passed"

    if tc.find("failure") is not None:
        status = "failed"
    elif tc.find("error") is not None:
        status = "error"
    elif tc.find("skipped") is not None:
        status = "skipped"

    # Collect custom properties
    properties = {}
    props_node = tc.find("properties")
    if props_node is not None:
        for prop in props_node.findall("property"):
            properties[prop.attrib["name"]] = prop.attrib.get("value", "")

    rows.append({
        "classname": classname,
        "name": name,
        "time": time,
        "status": status,
        "properties": properties,
    })

# -------------------
# Build Confluence content
# -------------------
summary_html = f"""
<h2>Test Report Summary</h2>
<ul>
<li>Total: {total}</li>
<li>Passed: {passed}</li>
<li>Failures: {failures}</li>
<li>Errors: {errors}</li>
<li>Skipped: {skipped}</li>
</ul>
"""

# Collect all unique property keys
all_props = set()
for r in rows:
    all_props.update(r["properties"].keys())
all_props = sorted(all_props)

# Build table header
table_html = "<table><tr><th>Class</th><th>Test</th><th>Status</th><th>Time (s)</th>"
for p in all_props:
    table_html += f"<th>{p}</th>"
table_html += "</tr>"

# Build table rows
for r in rows:
    table_html += f"<tr><td>{r['classname']}</td><td>{r['name']}</td><td>{r['status']}</td><td>{r['time']}</td>"
    for p in all_props:
        table_html += f"<td>{r['properties'].get(p, '')}</td>"
    table_html += "</tr>"

table_html += "</table>"

content = summary_html + "<h2>Test Results</h2>" + table_html

# -------------------
# Update Confluence page
# -------------------
page = requests.get(
    f"{CONFLUENCE_URL}/rest/api/content/{PAGE_ID}?expand=body.storage,version",
    auth=(USERNAME, API_TOKEN),
).json()

version = page["version"]["number"] + 1

payload = {
    "id": PAGE_ID,
    "type": "page",
    "title": page["title"],
    "version": {"number": version},
    "body": {"storage": {"value": content, "representation": "storage"}},
}

resp = requests.put(
    f"{CONFLUENCE_URL}/rest/api/content/{PAGE_ID}",
    json=payload,
    auth=(USERNAME, API_TOKEN),
)

print("Updated page:", resp.status_code)
