from __future__ import annotations

from backend.database import count_rows, insert_candidate, insert_job

SEED_JOBS = [
    {
        "slug": "ai-ml-engineer",
        "title": "AI/ML Engineer",
        "company": "NeuronForge",
        "location": "Bengaluru, India",
        "work_mode": "Hybrid",
        "summary": "Build matching intelligence, embeddings, and resume understanding pipelines.",
        "description": "Own the end-to-end machine learning experience for talent intelligence products, from experimentation to production APIs.",
        "core_skills": ["Python", "Machine Learning", "NLP", "SQL", "APIs"],
        "bonus_skills": ["PyTorch", "Docker", "AWS", "MLOps"],
        "certifications": [
            "AWS Certified Machine Learning - Specialty",
            "TensorFlow Developer Certificate",
        ],
        "responsibilities": [
            "Train and evaluate semantic matching models",
            "Design candidate scoring APIs for recruiter workflows",
            "Ship model monitoring and feedback loops",
        ],
        "experience_years": 2,
        "salary_range": "12-18 LPA",
    },
    {
        "slug": "data-analytics-specialist",
        "title": "Data Analytics Specialist",
        "company": "PulseGrid",
        "location": "Pune, India",
        "work_mode": "Remote",
        "summary": "Translate workforce and funnel data into dashboards, experiments, and operational insight.",
        "description": "Partner with growth and hiring teams to uncover demand trends, job fit patterns, and reporting opportunities.",
        "core_skills": ["SQL", "Excel", "Statistics", "Data Visualization", "Power BI"],
        "bonus_skills": ["Tableau", "Python", "ETL", "Experimentation"],
        "certifications": ["Microsoft Power BI Data Analyst", "Google Data Analytics"],
        "responsibilities": [
            "Build recruiter and operations dashboards",
            "Analyze conversion funnels for candidate quality",
            "Deliver weekly market intelligence reports",
        ],
        "experience_years": 1,
        "salary_range": "8-12 LPA",
    },
    {
        "slug": "full-stack-product-engineer",
        "title": "Full Stack Product Engineer",
        "company": "TalentMesh",
        "location": "Delhi NCR, India",
        "work_mode": "Hybrid",
        "summary": "Build candidate and recruiter experiences that feel fast, modern, and insight-rich.",
        "description": "Work across frontend and backend systems to ship responsive recruiter dashboards and candidate workflows.",
        "core_skills": ["React", "TypeScript", "Node.js", "APIs", "SQL"],
        "bonus_skills": ["Next.js", "Docker", "Testing", "UI Design"],
        "certifications": ["Meta Front-End Developer", "AWS Certified Developer - Associate"],
        "responsibilities": [
            "Ship polished dashboards with rich API integrations",
            "Build profile, recommendation, and workflow services",
            "Own performance, instrumentation, and quality",
        ],
        "experience_years": 2,
        "salary_range": "10-16 LPA",
    },
    {
        "slug": "cloud-devops-engineer",
        "title": "Cloud DevOps Engineer",
        "company": "ArcusPay",
        "location": "Hyderabad, India",
        "work_mode": "On-site",
        "summary": "Scale secure infrastructure that powers high-volume matching and analytics systems.",
        "description": "Automate deployment, observability, and reliability for products serving candidate insights and recruiter operations.",
        "core_skills": ["AWS", "Docker", "Kubernetes", "CI/CD", "Linux"],
        "bonus_skills": ["Terraform", "Python", "Monitoring", "Security"],
        "certifications": [
            "AWS Certified Solutions Architect - Associate",
            "Certified Kubernetes Administrator",
        ],
        "responsibilities": [
            "Manage cloud infrastructure and deployment pipelines",
            "Improve release reliability and runtime visibility",
            "Partner with product engineers on secure delivery",
        ],
        "experience_years": 2,
        "salary_range": "11-17 LPA",
    },
    {
        "slug": "talent-intelligence-analyst",
        "title": "Talent Intelligence Analyst",
        "company": "HireOrbit",
        "location": "Mumbai, India",
        "work_mode": "Remote",
        "summary": "Blend HR analytics, market insight, and AI-assisted recommendations for hiring teams.",
        "description": "Use data, experimentation, and prompt-driven insight generation to guide recruiting strategy and candidate coaching.",
        "core_skills": [
            "SQL",
            "Python",
            "Data Visualization",
            "Prompt Engineering",
            "Stakeholder Management",
        ],
        "bonus_skills": ["Machine Learning", "NLP", "Experimentation", "User Research"],
        "certifications": [
            "Google Advanced Data Analytics",
            "Prompt Engineering for Business",
        ],
        "responsibilities": [
            "Package talent-market insight for recruiters and students",
            "Translate analytics into action plans and experiments",
            "Own AI-assisted reporting and recommendation workflows",
        ],
        "experience_years": 1,
        "salary_range": "9-14 LPA",
    },
]

SEED_CANDIDATES = [
    {
        "name": "Aditi Rao",
        "headline": "ML Engineer focused on resume intelligence",
        "location": "Bengaluru, India",
        "years_experience": 2.5,
        "summary": "Shipped NLP-backed products for resume screening and recommendation workflows.",
        "resume_text": (
            "Aditi Rao is an ML engineer with 2.5 years of experience in Python, NLP, "
            "SQL, Docker, AWS, and API design. Built a semantic resume parser, deployed "
            "ranking services, and fine-tuned text classification pipelines with PyTorch."
        ),
        "skills": ["Python", "Machine Learning", "NLP", "SQL", "Docker", "AWS", "PyTorch", "APIs"],
        "certifications": ["AWS Certified Machine Learning - Specialty"],
        "projects": [
            "Built a semantic resume parser with Python and NLP for candidate scoring.",
            "Deployed ranking APIs with Docker and AWS for recruiter workflows.",
        ],
        "preferred_roles": ["AI/ML Engineer", "Talent Intelligence Analyst"],
    },
    {
        "name": "Rahul Mehta",
        "headline": "Full-stack engineer for hiring products",
        "location": "Delhi NCR, India",
        "years_experience": 2.0,
        "summary": "Builds recruiter workflows, analytics surfaces, and high-velocity product releases.",
        "resume_text": (
            "Rahul has 2 years of experience with React, TypeScript, Node.js, SQL, Next.js, "
            "Docker, and testing. Developed a job portal with interview scheduling, recruiter "
            "dashboards, and recommendation APIs."
        ),
        "skills": ["React", "TypeScript", "Node.js", "SQL", "APIs", "Next.js", "Docker", "Testing"],
        "certifications": ["Meta Front-End Developer"],
        "projects": [
            "Developed a recruiter dashboard with React and TypeScript.",
            "Built recommendation APIs and candidate workflow services with Node.js.",
        ],
        "preferred_roles": ["Full Stack Product Engineer"],
    },
    {
        "name": "Sneha Iyer",
        "headline": "Analytics specialist for hiring and growth teams",
        "location": "Pune, India",
        "years_experience": 1.8,
        "summary": "Turns hiring funnel data into crisp dashboards and decision-ready insights.",
        "resume_text": (
            "Sneha has 1.8 years of experience with SQL, Excel, Statistics, Power BI, Tableau, "
            "Python, and ETL. Created dashboards for operations teams and analyzed campaign "
            "performance using experimentation methods."
        ),
        "skills": ["SQL", "Excel", "Statistics", "Power BI", "Data Visualization", "Tableau", "Python", "ETL", "Experimentation"],
        "certifications": ["Google Data Analytics"],
        "projects": [
            "Created recruiter performance dashboards in Power BI and Tableau.",
            "Automated ETL reports and tracked funnel performance with SQL and Python.",
        ],
        "preferred_roles": ["Data Analytics Specialist", "Talent Intelligence Analyst"],
    },
    {
        "name": "Arjun Menon",
        "headline": "Cloud and platform engineer",
        "location": "Hyderabad, India",
        "years_experience": 3.1,
        "summary": "Scales secure infrastructure and deployment systems for product teams.",
        "resume_text": (
            "Arjun is a DevOps engineer with 3.1 years of experience in AWS, Docker, Kubernetes, "
            "CI/CD, Linux, Terraform, Python, monitoring, and security. Deployed microservices "
            "for fintech products and improved release automation."
        ),
        "skills": ["AWS", "Docker", "Kubernetes", "CI/CD", "Linux", "Terraform", "Python", "Monitoring", "Security"],
        "certifications": ["AWS Certified Solutions Architect - Associate", "Certified Kubernetes Administrator"],
        "projects": [
            "Automated CI/CD pipelines and Kubernetes deployments across environments.",
            "Built Terraform modules for secure AWS infrastructure and monitoring.",
        ],
        "preferred_roles": ["Cloud DevOps Engineer"],
    },
    {
        "name": "Meera Joshi",
        "headline": "Talent analytics and insight strategist",
        "location": "Mumbai, India",
        "years_experience": 1.4,
        "summary": "Brings analytics, stakeholder storytelling, and AI-assisted insight generation together.",
        "resume_text": (
            "Meera has 1.4 years of experience in SQL, Python, Data Visualization, prompt engineering, "
            "stakeholder management, experimentation, and user research. Produced workforce reports, "
            "built prompt workflows, and translated insights into hiring recommendations."
        ),
        "skills": ["SQL", "Python", "Data Visualization", "Prompt Engineering", "Stakeholder Management", "Experimentation", "User Research"],
        "certifications": ["Google Advanced Data Analytics", "Prompt Engineering for Business"],
        "projects": [
            "Built AI-assisted insight workflows for recruiting and workforce reporting.",
            "Presented talent-market dashboards to leadership and hiring teams.",
        ],
        "preferred_roles": ["Talent Intelligence Analyst", "Data Analytics Specialist"],
    },
]


def seed_database() -> None:
    if count_rows("jobs") == 0:
        for job in SEED_JOBS:
            insert_job(job)

    if count_rows("candidates") == 0:
        for candidate in SEED_CANDIDATES:
            insert_candidate(candidate)

