"""Free, editable templates. Content is plain HTML/JSON so users can edit everything in the Studio."""
def _h(*parts): return "".join(parts)

TEMPLATES = {
 "resume": {"title": "Professional Resume", "kind": "docx", "content": _h(
   "<h1>Your Name</h1><p>City, Country | email@example.com | +91 00000 00000 | github.com/username | linkedin.com/in/username</p>",
   "<h2>Summary</h2><p>Two or three sentences describing your focus, strongest skills and the kind of role you want.</p>",
   "<h2>Education</h2><p><strong>B.Tech, Computer Science (AI &amp; ML)</strong> | Your University | 2022 to 2026</p>",
   "<h2>Skills</h2><ul><li>Languages: Python, Java, SQL</li><li>AI/ML: scikit-learn, PyTorch</li><li>Web: React, FastAPI</li></ul>",
   "<h2>Projects</h2><ul><li><strong>Project name</strong>: what it does, the tech used and a measurable result.</li></ul>",
   "<h2>Experience</h2><p><strong>Role</strong>, Company | Dates</p><ul><li>Action verb + what you did + measurable outcome.</li></ul>",
   "<h2>Certifications</h2><ul><li>Certification name, issuer, year</li></ul>")},
 "cover-letter": {"title": "Cover Letter", "kind": "docx", "content": "<p>Date</p><p>Hiring Manager<br>Company Name</p><p>Dear Hiring Manager,</p><p>I am writing to apply for the [Role] position. [One sentence on why this company.]</p><p>[One paragraph: your most relevant project or experience with a measurable result.]</p><p>[One paragraph: how your skills match the job requirements.]</p><p>Thank you for your time and consideration.</p><p>Sincerely,<br>Your Name</p>"},
 "internship-application": {"title": "Internship Application", "kind": "docx", "content": "<h1>Application for Internship: [Role]</h1><p>To, The Hiring Team, [Company]</p><p>Subject: Application for [Role] Internship</p><p>I am a final-year B.Tech student in Computer Science (AI &amp; ML) seeking an internship where I can apply [skills].</p><h2>Relevant Projects</h2><ul><li>Project 1</li><li>Project 2</li></ul><h2>Availability</h2><p>Start date, duration, location preference.</p>"},
 "project-report": {"title": "Project Report", "kind": "docx", "content": "<h1>Project Title</h1><p>Name | Roll No | Guide | Department</p><h2>Abstract</h2><p></p><h2>1. Introduction</h2><p></p><h2>2. Problem Statement</h2><p></p><h2>3. Objectives</h2><ul><li></li></ul><h2>4. Methodology</h2><p></p><h2>5. System Architecture</h2><p></p><h2>6. Results</h2><p></p><h2>7. Conclusion and Future Work</h2><p></p><h2>References</h2><ol><li></li></ol>"},
 "academic-report": {"title": "Academic Report", "kind": "docx", "content": "<h1>Title</h1><p>Course | Instructor | Date</p><h2>Introduction</h2><p></p><h2>Discussion</h2><p></p><h2>Conclusion</h2><p></p><h2>References</h2><ol><li></li></ol>"},
 "research-paper": {"title": "Research Paper", "kind": "docx", "content": "<h1>Paper Title</h1><p>Authors | Affiliation</p><h2>Abstract</h2><p></p><h2>1. Introduction</h2><p></p><h2>2. Related Work</h2><p></p><h2>3. Method</h2><p></p><h2>4. Experiments and Results</h2><p></p><h2>5. Limitations</h2><p></p><h2>6. Conclusion</h2><p></p><h2>References</h2><ol><li></li></ol>"},
 "business-proposal": {"title": "Business Proposal", "kind": "docx", "content": "<h1>Proposal: [Title]</h1><h2>Executive Summary</h2><p></p><h2>Problem</h2><p></p><h2>Proposed Solution</h2><p></p><h2>Timeline</h2><table><tr><td>Phase</td><td>Deliverable</td><td>Date</td></tr><tr><td></td><td></td><td></td></tr></table><h2>Budget</h2><p></p><h2>Next Steps</h2><p></p>"},
 "meeting-notes": {"title": "Meeting Notes", "kind": "docx", "content": "<h1>Meeting Notes</h1><p>Date | Attendees</p><h2>Agenda</h2><ul><li></li></ul><h2>Discussion</h2><p></p><h2>Action Items</h2><table><tr><td>Task</td><td>Owner</td><td>Due</td></tr><tr><td></td><td></td><td></td></tr></table>"},
 "study-notes": {"title": "Study Notes", "kind": "docx", "content": "<h1>Subject: Topic</h1><h2>Key Concepts</h2><ul><li></li></ul><h2>Definitions</h2><p></p><h2>Examples</h2><p></p><h2>Questions to Revise</h2><ol><li></li></ol>"},
 "presentation": {"title": "Project Presentation", "kind": "pptx", "content": {"theme": "midnight", "slides": [
   {"layout": "title", "title": "Project Title", "body": "Your name | Department | Date"},
   {"layout": "content", "title": "Introduction", "body": "Context\nWhy it matters"},
   {"layout": "content", "title": "Problem Statement", "body": "What problem are you solving?\nWho is affected?"},
   {"layout": "content", "title": "Objectives", "body": "Objective 1\nObjective 2\nObjective 3"},
   {"layout": "content", "title": "Methodology", "body": "Data\nModel / approach\nEvaluation"},
   {"layout": "content", "title": "Architecture", "body": "Frontend\nBackend\nDatabase"},
   {"layout": "two-column", "title": "Results", "body": "What worked", "body2": "What did not"},
   {"layout": "content", "title": "Conclusion", "body": "Key takeaways\nFuture work"},
   {"layout": "title", "title": "Thank you", "body": "Questions?"}]}},
 "spreadsheet-tracker": {"title": "Job Application Tracker", "kind": "xlsx", "content": {"sheets": [{"name": "Applications", "rows": [["Company", "Role", "Applied on", "Status", "Follow-up", "Salary (LPA)"], ["", "", "", "", "", ""], ["", "", "", "", "", ""]], "styles": {"A1": {"bold": True, "bg": "#E0E7FF", "border": True}, "B1": {"bold": True, "bg": "#E0E7FF", "border": True}, "C1": {"bold": True, "bg": "#E0E7FF", "border": True}, "D1": {"bold": True, "bg": "#E0E7FF", "border": True}, "E1": {"bold": True, "bg": "#E0E7FF", "border": True}, "F1": {"bold": True, "bg": "#E0E7FF", "border": True}}}]}},
}
