SKYLINE ERP V8 - CUSTOMER QR FEEDBACK + HYBRID WINDOWS APP
==========================================================

V8 keeps the V7 application and adds Customer Experience / QR Feedback.

CUSTOMER QR FEEDBACK
--------------------
1. Open the ERP server using QMS_Project\START_SERVER.bat or the Windows hybrid app.
2. Sign in as Owner and open Customer Feedback.
3. Add active departments first in the Departments module if none exist.
4. In Customer Feedback, set the Customer-accessible server address. For phones on
   the same Wi-Fi, enter the server PC's LAN IP, for example http://192.168.1.10:8765.
   Do not leave localhost / 127.0.0.1 for a QR that customers scan on other devices.
5. Refresh QR codes, then Copy Link or Print QR for each department.
6. Customer scans the QR, chooses 1-5 stars, selects the rating area, chooses Feedback /
   Complaint / Appreciation, optionally enters name/mobile, and submits a comment.
7. Responses are saved in Customer Feedback (cust) and the department-wise rating
   summary shows response counts, average rating, and open complaints.

NETWORK NOTE
------------
The QR URL must be reachable by the customer's device. For local Wi-Fi, use the server
PC's private LAN IP and allow TCP port 8765 through the Windows Firewall on a trusted
private network. For remote customers, deploy behind HTTPS; do not expose the raw HTTP
server port directly to the public internet.

DEMO
----
1_DEMO_double_click.html is a localStorage-only demo. It supports local test feedback
through the Test feedback button, but it cannot host a real public QR endpoint or collect
feedback from customer phones. Use the running server for live QR feedback.

WINDOWS
-------
Run Windows_Client\SKYLINE_APP.bat. For a standalone EXE folder, run
QMS_Project\BUILD_WINDOWS_APP.bat on Windows with Python installed. The build script
bundles the QR encoder vendor package. The EXE build itself was not executed in this
Linux test environment.

SECURITY
--------
Default owner password is admin123. Change it before production. Back up data regularly.
The QR feedback form is public by design; submissions are rate-limited. Customer name
and mobile are optional. Restrict access to the server using a trusted network / HTTPS.

V8 validation results are in TEST_REPORT_V8.txt. Browser automation and real Windows
execution remain subject to testing on a normal Windows PC because this build environment
blocks Chromium navigation and is Linux.
