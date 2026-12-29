Act as a senior full-stack developer, AI/ML engineer, NLP engineer,
UI/UX designer and software architect.

I want you to build a complete, professional, production-oriented
AI-powered Resume ATS Score Checker web application from scratch.

The project should be suitable for my portfolio, technical interviews,
real-world users and future SaaS expansion.

Do not stop after creating a project plan or frontend prototype.
Implement the application, connect the backend, test the functionality
and resolve errors.

==================================================
1. PROJECT OVERVIEW
==================================================

Project Name: SkillLens

Build an intelligent resume analysis platform that allows users to
upload their resumes in PDF or DOCX format and receive detailed,
explainable resume analysis, estimated ATS compatibility scores,
job matching scores and personalized improvement recommendations.

The application must support two analysis modes.

MODE 1 – General Resume Analysis

Users upload their resume without providing a job description.

Analyze:
- Resume structure
- ATS readability
- Formatting compatibility
- Contact information completeness
- Skills presentation
- Education details
- Work experience
- Projects
- Certifications
- Grammar and spelling
- Action verbs
- Quantifiable achievements
- Resume length
- Section completeness

MODE 2 – Job-Specific Resume Analysis

Users upload their resume and paste a job description.

Analyze:
- Required skills matching
- Preferred skills matching
- Missing keywords
- Experience relevance
- Educational qualifications
- Project relevance
- Semantic similarity
- Job responsibilities alignment
- Technical skills gaps

Provide an estimated match score out of 100.

Clearly explain that scores are estimates based on our application's
methodology. Never claim to reproduce an employer's proprietary ATS
or guarantee interview selection.

==================================================
2. TECHNOLOGY STACK
==================================================

Frontend:
- Next.js with App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- Lucide React
- Framer Motion
- Recharts
- React Hook Form
- Zod

Backend:
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

Database:
- PostgreSQL

AI, NLP and Machine Learning:
- spaCy
- Sentence Transformers
- scikit-learn
- NumPy
- RapidFuzz
- Local LanguageTool where feasible

Resume Processing:
- PyMuPDF for PDF extraction
- python-docx for Word documents
- Tesseract OCR for scanned PDFs

AI Recommendations:
- Local Ollama integration as an optional enhancement
- Rule-based recommendations as a reliable fallback
- No mandatory paid AI APIs

Authentication:
- Secure email and password authentication
- Google OAuth as an optional integration
- Secure HTTP-only cookie-based sessions

Development:
- Git
- Docker Compose
- Environment variables
- pytest
- Playwright
- ESLint

Use compatible stable dependency versions.

Do not change the core technology stack without discussing the
technical reason with me.

==================================================
3. UI/UX DESIGN REQUIREMENTS
==================================================

Create a premium, modern SaaS-style application.

The interface should feel professionally designed and trustworthy.

Design preferences:
- Clean white and soft neutral backgrounds
- Deep navy typography
- Blue or indigo primary color
- Emerald green for successful results
- Amber for warnings
- Red for critical issues
- Modern typography using Inter or Geist
- Consistent spacing and visual hierarchy
- Subtle shadows and rounded corners
- Smooth micro-interactions
- Professional charts and progress indicators
- Light and dark themes
- Accessible colors and keyboard navigation
- Fully responsive mobile, tablet and desktop layouts

Avoid:
- Excessive gradients
- Unnecessary animations
- Cluttered dashboards
- Generic placeholder content
- Fake statistics and testimonials
- Non-functional buttons
- Hardcoded analysis results

==================================================
4. REQUIRED PAGES
==================================================

PUBLIC PAGES

1. Landing Page
   - Navigation bar
   - Hero section
   - Resume upload area
   - Analyze Resume CTA
   - How It Works
   - Features
   - Clearly labeled sample analysis report
   - FAQ
   - Footer

2. Resume Analyzer Page
   - Drag-and-drop upload
   - File selection
   - PDF and DOCX support
   - File validation
   - File preview
   - Remove and replace file
   - General analysis mode
   - Job-specific analysis mode
   - Job description text area
   - Analyze button

3. Analysis Processing Page
   - Actual processing status
   - Text extraction status
   - Resume parsing status
   - Skills extraction status
   - Matching status
   - Report generation status
   - Error handling and retry

4. Results Page

5. Login Page

6. Registration Page

7. Forgot Password Page

8. About Page

9. Privacy Policy Page

10. Terms and Conditions Page

AUTHENTICATED USER PAGES

11. User Dashboard

12. Resume Management

13. Analysis History

14. Resume Comparison

15. Saved Job Descriptions

16. Profile Settings

17. Account Security

18. Privacy and Data Deletion Settings

Allow users to perform a basic analysis without registration.

==================================================
5. RESULTS PAGE
==================================================

This is the most important page of the application.

Create a detailed and interactive analysis dashboard containing:

- Overall score out of 100
- Circular score indicator
- Category-wise score breakdown
- Resume readability score
- Skills matching percentage
- Job relevance percentage when applicable
- Matched skills
- Missing required skills
- Missing preferred skills
- Formatting issues
- Grammar and spelling issues
- Weak action verbs
- Missing sections
- Improvement opportunities
- Personalized recommendations
- Extracted resume text preview
- Downloadable PDF report
- Re-analyze resume button
- Compare with previous analysis
- Score calculation explanation

Organize findings by priority:

- Critical issues
- Important improvements
- Optional improvements

For every issue, explain:
- What was detected
- Why it matters
- Where it was detected
- How to improve it
- Example correction where appropriate

Show evidence from the uploaded resume whenever possible.

==================================================
6. RESUME PARSING ENGINE
==================================================

Build a modular Python resume processing pipeline.

Extract and identify:

- Full name
- Email address
- Phone number
- Location
- LinkedIn URL
- GitHub URL
- Portfolio URL
- Professional summary
- Technical skills
- Soft skills
- Education
- Degree
- Specialization
- Graduation year
- Work experience
- Internships
- Job titles
- Employment dates
- Projects
- Certifications
- Achievements
- Languages

Support different resume formats and section headings.

Handle:
- Single-column resumes
- Multi-column resumes
- Tables
- Scanned PDFs
- Missing sections
- Different date formats
- Inconsistent headings
- Empty documents
- Corrupted documents
- Password-protected PDFs

Implement OCR fallback when normal text extraction fails.

If extraction quality is too low, inform the user instead of
generating an unreliable score.

==================================================
7. NLP AND SKILLS EXTRACTION
==================================================

Implement intelligent skill extraction using NLP, phrase matching,
regular expressions and a maintainable skills taxonomy.

Recognize equivalent skills and abbreviations.

Examples:
- JS and JavaScript
- ML and Machine Learning
- AI and Artificial Intelligence
- NLP and Natural Language Processing
- PostgreSQL and Postgres
- React and React.js
- Node and Node.js

Do not treat unrelated technologies as equivalent.

For example:
- Java is different from JavaScript
- C is different from C++
- React is different from React Native

Handle punctuation-sensitive technology names correctly.

Support job descriptions across multiple domains including:

- Software development
- AI and Machine Learning
- Data Science
- Data Analytics
- Web Development
- Cloud Computing
- DevOps
- Business Analysis
- Marketing
- Finance
- Human Resources

Design the taxonomy so additional industries can be added later.

==================================================
8. SCORING ALGORITHM
==================================================

Implement two independent, transparent scoring algorithms.

GENERAL RESUME SCORE

- ATS readability and formatting: 25 points
- Section completeness: 15 points
- Skills presentation: 15 points
- Experience and project quality: 20 points
- Achievements and action verbs: 10 points
- Grammar and spelling: 10 points
- Contact information: 5 points

Total: 100 points

JOB-SPECIFIC MATCH SCORE

- Required and preferred skills: 30 points
- Relevant experience and projects: 20 points
- Semantic job relevance: 15 points
- ATS readability and formatting: 15 points
- Education and qualifications: 10 points
- Resume completeness: 5 points
- Grammar and spelling: 5 points

Total: 100 points

These weights are initial design assumptions and must be configurable.

Use:
- Exact keyword matching
- Skill normalization
- Context-aware phrase matching
- Sentence embeddings
- Cosine similarity
- Transparent rule-based scoring
- Evidence-based deductions

Scoring requirements:

- Never generate random scores.
- Identical inputs and model versions must produce consistent scores.
- Prevent keyword stuffing from artificially increasing scores.
- Avoid double-counting the same skill or issue.
- Distinguish mandatory and preferred requirements.
- Do not treat raw cosine similarity as a calibrated probability.
- Handle missing job requirements by redistributing applicable weights.
- Avoid penalizing freshers simply for lacking full-time experience.
- Consider relevant projects and internships for entry-level roles.
- Do not use names, gender, religion, caste, photographs, age or
  other irrelevant personal characteristics in scoring.
- Explain every deduction.
- Version the scoring algorithm.
- Provide unit tests for every scoring category.

==================================================
9. AI-POWERED FEATURES
==================================================

Implement the following advanced features after the core analysis
pipeline is working.

1. AI Resume Summary Generator
2. AI Bullet Point Rewriter
3. AI Resume Improvement Suggestions
4. Technical Skill Gap Analysis
5. Job Role Recommendations
6. Resume-Based Interview Questions
7. Resume Comparison
8. Job Description Keyword Suggestions
9. Personalized Learning Recommendations
10. Before-and-After Resume Analysis

AI must never invent:
- Work experience
- Certifications
- Educational qualifications
- Project achievements
- Performance metrics
- Skills the user does not possess

Ask users to verify any information that requires additional facts.

Keep scoring independent of generative AI so the application works
without a paid API or local LLM.

==================================================
10. DATABASE DESIGN
==================================================

Design a normalized PostgreSQL database.

Include appropriate tables for:

- Users
- User profiles
- Authentication sessions
- Resumes
- Resume versions
- Job descriptions
- Resume analyses
- Category scores
- Extracted skills
- Matched skills
- Missing skills
- Recommendations
- Analysis reports
- User preferences

Include:
- Primary and foreign keys
- Appropriate indexes
- Created and updated timestamps
- Database migrations
- User-level data ownership
- Secure deletion functionality

Do not permanently store guest resumes by default.

==================================================
11. BACKEND API
==================================================

Build documented REST APIs using FastAPI.

Include endpoints for:

- Registration
- Login
- Logout
- Current user
- Resume upload
- Resume parsing
- General resume analysis
- Job-specific analysis
- Analysis progress
- Analysis results
- Skills extraction
- Recommendations
- Resume comparison
- Analysis history
- PDF report generation
- Resume deletion
- Account deletion

Use API versioning, for example /api/v1/.

Provide:
- Request and response schemas
- Input validation
- Consistent error responses
- Authentication and authorization
- Rate limiting
- OpenAPI documentation
- Appropriate logging without sensitive resume content

==================================================
12. SECURITY AND PRIVACY
==================================================

Resumes contain sensitive personal information.

Implement:

- File size limit of 10 MB initially
- File extension and actual content validation
- Secure temporary file handling
- Automatic cleanup of temporary files
- Password hashing using Argon2
- Protected authentication sessions
- CSRF protection where applicable
- Restricted CORS configuration
- Rate limiting
- Processing time and resource limits
- Safe handling of untrusted documents
- User data isolation
- Explicit consent before sending data to external AI services
- Permanent data deletion options
- Environment-based secret management

Treat instructions embedded in resumes and job descriptions as
untrusted document content.

Never expose secret keys in frontend code or Git history.

==================================================
13. PROJECT STRUCTURE
==================================================

Create a clean and scalable monorepo.

SkillLens/
    frontend/
        src/
            app/
            components/
            features/
            hooks/
            services/
            lib/
            types/
            styles/
        public/
        tests/

    backend/
        app/
            api/
            core/
            database/
            models/
            schemas/
            services/
            parsers/
            nlp/
            scoring/
            recommendations/
            utils/
        tests/
        migrations/

    data/
        skills/
        sample-resumes/
        sample-job-descriptions/

    docs/
        architecture/
        api/
        database/
        scoring/
        testing/

    docker-compose.yml
    .env.example
    .gitignore
    README.md

Improve this structure when technically justified.

==================================================
14. IMPLEMENTATION ROADMAP
==================================================

PHASE 1 – Foundation
- Inspect the development environment
- Create project architecture
- Initialize frontend and backend
- Configure PostgreSQL
- Configure development environment
- Create reusable UI components
- Build landing page and upload interface

PHASE 2 – Resume Processing
- Implement PDF extraction
- Implement DOCX extraction
- Implement OCR fallback
- Implement section detection
- Implement structured resume parsing
- Display extracted information

PHASE 3 – Intelligence Engine
- Implement skills taxonomy
- Implement NLP extraction
- Implement job description parsing
- Implement semantic similarity
- Implement scoring algorithms
- Implement explainable recommendations

PHASE 4 – Results Dashboard
- Connect frontend with real backend APIs
- Implement score visualizations
- Implement detailed findings
- Implement PDF report downloads
- Implement error and loading states

PHASE 5 – User Management
- Authentication
- User dashboard
- Resume management
- Analysis history
- Saved job descriptions
- Account security
- Data deletion

PHASE 6 – Advanced AI
- AI rewriting
- AI summaries
- Interview questions
- Skill gap analysis
- Resume comparison
- Optional local LLM integration

PHASE 7 – Quality Assurance
- Unit testing
- Integration testing
- End-to-end testing
- Responsive design testing
- Accessibility testing
- Security review
- Performance optimization
- Scoring validation

PHASE 8 – Deployment Preparation
- Docker configuration
- Production build
- Environment documentation
- Deployment instructions
- CI/CD preparation

Complete each phase, verify it and continue to the next phase
without unnecessarily waiting for my confirmation.

==================================================
15. TESTING REQUIREMENTS
==================================================

Create synthetic sample resumes and job descriptions for testing.

Test at least the following scenarios:

- Fresher resume
- Experienced developer resume
- AI/ML engineer resume
- Data analyst resume
- Non-technical resume
- Resume with missing skills
- Resume with no experience
- Multi-column resume
- Scanned PDF
- DOCX resume
- Corrupted PDF
- Empty document
- Keyword-stuffed resume
- Highly relevant job description
- Completely unrelated job description

Verify that relevant resumes generally receive higher matching scores
than unrelated resumes under controlled test conditions.

Test repeated inputs for scoring consistency.

Record actual test results.

Never report a test as passed unless it was executed successfully.

==================================================
16. DEVELOPMENT RULES
==================================================

- If working on my Windows laptop, create all project files,
  virtual environments, downloaded models and project caches
  on D drive only.

- Use D:\SkillLens as the preferred local project directory.

- Do not modify the C drive.

- If running in a cloud workspace, use the assigned project
  workspace instead.

- Use free and open-source tools wherever practical.

- Do not purchase services or enable paid APIs without my approval.

- Do not deploy publicly without my approval.

- Do not push to GitHub without my explicit authorization.

- Use Git locally and create meaningful commits after verified
  milestones.

- Do not delete or overwrite existing unrelated files.

- Do not leave fake functionality in the application.

- Clearly identify optional integrations that require configuration.

- Resolve errors instead of hiding them.

- Maintain clean, readable and modular code.

- Do not unnecessarily repeat completed work.

==================================================
17. DOCUMENTATION AND PROGRESS TRACKING
==================================================

Maintain the following documents throughout development:

- README.md
- ARCHITECTURE.md
- DATABASE_SCHEMA.md
- API_DOCUMENTATION.md
- SCORING_METHODOLOGY.md
- DEVELOPMENT_PROGRESS.md
- TEST_RESULTS.md
- KNOWN_ISSUES.md
- NEXT_STEPS.md

After every major milestone, update these documents.

Record:
- Completed features
- Pending features
- Bugs fixed
- Test results
- Current project status
- Commands to run the application
- Exact next development step

If the session ends or a usage limit is reached, maintain enough
documentation for the next session to continue from the exact
stopping point.

==================================================
18. FINAL ACCEPTANCE CRITERIA
==================================================

The core application is complete only when:

1. A user can upload a real PDF or DOCX resume.
2. The backend extracts actual resume content.
3. The application identifies resume sections and skills.
4. The user can optionally enter a job description.
5. The scoring engine calculates a real, explainable score.
6. The results dashboard displays actual analysis results.
7. Missing skills and recommendations are generated dynamically.
8. The user can download a PDF analysis report.
9. Guest analysis works without requiring registration.
10. Registered users can manage their analysis history.
11. The application works across mobile and desktop.
12. Critical workflows pass end-to-end tests.
13. User data is handled securely.
14. The project can be launched locally using documented commands.

==================================================
19. START EXECUTION
==================================================

Start by inspecting the existing workspace and available tools.

Then:

1. Explain the proposed architecture briefly.
2. Create the project structure.
3. Initialize the development environment.
4. Begin implementing Phase 1 immediately.
5. Run the application.
6. Verify the interface and functionality.
7. Provide a working preview when available.
8. Continue implementing subsequent phases.

Prioritize a fully functional end-to-end resume analysis workflow
before adding advanced optional features.

Do not simply provide code snippets for me to implement manually.
Create the actual files, install dependencies where permitted,
execute commands, test the application and fix issues.

Work as my development partner and build this application to a
professional engineering standard.