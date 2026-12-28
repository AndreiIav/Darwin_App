# Overview
This Flask application offers a way to search the content of  magazines digitized by *Biblioteca Centrală Universitară "Lucian Blaga" Cluj-Napoca*(*"Lucian Blaga" Central University Library of Cluj-Napoca*) at [https://documente.bcucluj.ro/periodice.html](https://documente.bcucluj.ro/periodice.html).
The app was created mostly for learning purposes but it also tries to add a functionality that is missing from the library website.

# Website link
This app can be accessed at: [https://heritage-lib.com](https://heritage-lib.com).

# Key Features
- **ability to search after keywords**
- **filter results by magazine name**
- **see previews of results with the keyword highlighted**
- **display the details of the magazine where a result was found**
- **ability to access the magazine on the library website by following its link**

# Technical Features
### Querying Data
- The app leverages the _SQLite_ _FTS5_ extension to enable efficient and fast full-text search capabilities.

### Rendering Dynamic and Responsive Pages
- The app utilizes _Jinja2_ templating engine to dynamically render HTML pages.
- The app incorporates _Bootstrap_ to create responsive pages.

### Logging
- In **development**, **test** and **demo** the app utilizes _concurrent_log_handler_ for concurrent access to log files.
- In **production**, logging is handled by _Gunicorn_, which is configured to manage and log server activity efficiently.

### Caching
- In **development**, **test** and **demo**, caching is implemented using _Flask-Caching_ with the _SimpleCache_ backend for quick, in-memory caching.
- In **production**, _Flask-Caching_ is configured with a _Redis_ backend to provide more robust, persistent caching.

### Deployment
- In **production**, the app is served using _Nginx_ as a reverse proxy and _Gunicorn_ as the WSGI application server. 

# Demo App Installation Instructions
A demo version of this app can be run locally by following the next steps. 

Pull down the source code from GitHub:\
`git clone https://github.com/AndreiIav/Darwin_App`

Change the current working directory to the 'Darwin_App' directory. 

Create and activate a virtual environment:\
On Linux:\
Create the virtual environment:\
`python3 -m venv venv`\
Activate the virtual environment:\
`source venv/bin/activate`

On Windows:\
Create the virtual environment:\
`python -m venv venv`\
Activate the virtual environment:\
`venv\Scripts\activate`

**Note**: run Python, Flask and pytest commands below from the virtual environment.

Install the runtime Python packages:\
`python -m pip install -r requirements.txt`

The requirements files serve different purposes:

| Purpose | Requirements file | Install command |
| --- | --- | --- |
| Run the local demo | [requirements.txt](requirements.txt) | `python -m pip install -r requirements.txt` |
| Develop, lint and run tests | [requirements-dev.txt](requirements-dev.txt) | `python -m pip install -r requirements-dev.txt` |
| Run production on Linux | [requirements-prod.txt](requirements-prod.txt) | `python -m pip install -r requirements-prod.txt` |

Development and production requirements both include the shared runtime file.
Development adds Ruff, pytest, coverage and Playwright tooling; production adds
Gunicorn 27.0.1, matching the version reported from production on Python 3.12.16.
Gunicorn is intended for Linux production and is not part of the native Windows
demo/development installation. Docker installs the production requirements and
excludes local `venv/` and `.venv/` directories from its build context;
CI installs the development requirements. The existing package pins are retained,
with pytest explicitly pinned to 8.4.2. Indirect dependencies are not fully locked.

These commands install the selected packages but do not remove previously
installed tools. Use a fresh virtual environment or rebuilt Docker image to
verify an installation containing only the selected requirements. Keep dependency
changes in the relevant file; shared runtime packages belong in `requirements.txt`.

In order for the app to run, a SQLite database with correct data is needed.\
The demo database can be created using this command:\
`flask database create demo`

(When needed) the demo SQLite database can be deleted using this command:\
`flask database remove demo`

# Running the demo version of the application
Run the development server to serve the demo Flask application:\
`flask --app wsgi_demo run`

Navigate to 'http://127.0.0.1:5000/' in your favorite web browser to view the website !\
**Note**: the demo database offers access to two magazines and their data.
Some keywords that will yield results are: 'transilvania', 'bucuresti', 'scoala'.

# Editing stylesheets

Flask and Docker use the committed stylesheet at
[`application/static/css/main.min.css`](application/static/css/main.min.css).
Running the app or building its Docker image does not require Node.js or npm.

For stylesheet development, use Node.js 24 LTS with npm to match CI. The project's
Sass compiler and frontend dependency versions are recorded in
[`frontend/package.json`](frontend/package.json) and its lockfile. Bootstrap
version is 5.3.9.

Run these commands from the repository root. npm commands do not require a Python
virtual environment. On Windows PowerShell, use `npm.cmd` in place of `npm` if
script execution policy blocks `npm.ps1`.

Install the locked frontend dependencies locally:

```shell
npm --prefix frontend ci
```

Edit [`frontend/sass/main.scss`](frontend/sass/main.scss), then rebuild the CSS:

```shell
npm --prefix frontend run build:css
```

To rebuild automatically while editing, run:

```shell
npm --prefix frontend run watch:css
```

Stop the watcher with Ctrl+C. Both commands write compressed CSS to
`application/static/css/main.min.css` without source maps. After fixing a Sass
error, rebuild successfully before checking the app; failed builds do not write
an error stylesheet and can remove the previous CSS output.

Include the Sass changes and regenerated CSS together in the reviewed change.
Edit your Sass source rather than the generated CSS or Bootstrap's installed
files. `npm ci` recreates `frontend/node_modules/` from the lockfile. Installed
packages are ignored by Git, and Docker excludes the entire `frontend/` directory
and any `node_modules` directories. Bootstrap's full license notice is retained
in [`application/static/licenses/bootstrap-LICENSE.txt`](application/static/licenses/bootstrap-LICENSE.txt).

CI installs the locked dependencies, rebuilds the stylesheet and compares it with
the CSS from the checkout. It fails if the generated bytes differ, or if the CSS
is missing or compilation fails. If CI reports stale CSS, run the build command
above and include the regenerated file. Bootstrap's existing Sass deprecation
warnings may still appear; they are not compilation failures.

To check the appearance manually, hard-refresh the running app and inspect the
search highlight color and padding, results expand/collapse button, pagination,
and layout at desktop and narrow screen widths.

# Testing
Install the development requirements in your virtual environment before running
lint, test or coverage commands:

```shell
python -m pip install -r requirements-dev.txt
```

Run the Python lint check:\
`ruff check .`

Run all unit and functional tests:\
`pytest -k "not end-to-end"`

To run the end-to-end tests:
Create the test database:\
`flask --app wsgi_demo database create test`

Install Playwright browsers and dependencies if needed:\
`playwright install --with-deps`

Run end-to-end tests:\
`pytest -k end-to-end`

To check unit and functional test coverage without browser/database preparation:\
`pytest -k "not end-to-end" --cov-report term-missing --cov=application`

When no longer needed, the browser-test database can be deleted using:\
`flask --app wsgi_demo database remove test`

# Key Python Modules Used
- **Flask**: a micro-framework for web application development
- **Flask-SQLAlchemy**:  ORM (Object Relational Mapper) for Flask
- **Flask-WTF**: a Flask extension that integrates the WTForms library, which provides useful features for creating and handling forms in a simple way for a Flask web application
- **Flask-Caching**: a Flask extension that adds caching support for various backends
- **pytest**: framework for testing Python projects
- **pytest-cov**: pytest extension for running coverage\.py to check code coverage of tests
- **pytest-playwright**:  a Pytest plugin to write end-to-end tests
- **python-dotenv**: a Python library for reading .env files

