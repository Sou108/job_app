# Job App – Flask Job Portal

A web-based Job Portal application built using Flask where employers can post jobs and candidates can browse and apply.

## Features

* User registration and login
* Employer dashboard
* Candidate dashboard
* Post job listings
* View available jobs
* Apply for jobs
* Search/filter jobs
* Responsive frontend

## Tech Stack

* Python
* Flask
* HTML
* CSS
* SQLite
* Jinja Templates

## Project Structure

```text
job_website/
│
├── app.py
├── requirements.txt
├── instance/
│   └── jobs.db
├── static/
│   └── style.css
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── applications.html
│   ├── post_job.html
│   └── ...
```

## Installation

Clone repository:

```bash
git clone https://github.com/Sou108/job_app.git
```

Move into project:

```bash
cd job_app
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run application:

```bash
python app.py
```

Open browser:

```text
http://127.0.0.1:5000
```

## Future Improvements

* Email notifications
* Resume upload
* Admin panel
* Authentication enhancements
* Cloud deployment

## Author

Souradip Jana
GitHub: https://github.com/Sou108
