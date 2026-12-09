# Rubric for review: AI Engineer (UniAthena), `ai_engineer_v1`

> Generated from `roles/ai_engineer.yaml` and `roles/rubrics/ai_engineer_v1.yaml`. Do not edit by hand.
> Source: Screening_Evaluation_criteria (HR draft), UniAthena, AI Engineer 1-3 years.
> **Values marked (demo) are examples, not HR-approved rules.**

## 1. How a score is calculated

1. After the call, the scorer rates each competency **1 to 5, or NE (not evaluated)**, and quotes the transcript for every rating.
2. Code converts each rating to 0-100: `(rating - 1) / 4 x 100`. So 1 = 0, 2 = 25, 3 = 50, 4 = 75, 5 = 100.
3. The final score is the **weighted average over rated competencies only**. NE never counts as a low score.
4. **Coverage** = the share of total weight that was rated. Below **70%**, there is no final score; the candidate goes to *needs review*.
5. Logistics and personal-alignment notes are shown to HR as flags. They **never change the score**.

## 2. Rating scale

| Rating | Meaning |
|---|---|
| 1 | Limited. Major gaps shown, even though the question was clear. |
| 2 | Developing. Partial understanding with material gaps. |
| 3 | Adequate. Sound fundamentals and plausible reasoning. |
| 4 | Strong. Specific application, coherent reasoning and trade-offs. |
| 5 | Excellent. Strong evidence of independent application, validation and limitations. |
| NE | NE (stored as null). Not asked, declined, interrupted or not enough evidence. NE is never a zero and never a 1. It lowers coverage, not the score. |

## 3. Rules the scorer must follow

1. Rate only what the candidate said in this call. Every rating quotes the transcript.
2. No quote, no rating: if the topic was not covered, the rating is NE.
3. Judge the reasoning, not the delivery: never use accent, pitch, speed, emotion, gender, name, age, college or hometown.
4. Minor grammar mistakes and simple English never lower a rating.
5. A resume claim the candidate did not explain in the call is not evidence.
6. Accept any valid method, not only the one the rater would choose.
7. Rate each competency on its own; one strong answer must not lift unrelated ratings.
8. Aria never says whether an answer was good, and never coaches.

## 4. Scored competencies (total 100)

| ID | Competency | Weight | Asked in phase |
|---|---|---|---|
| C01 | Engineering | 15 | 3 |
| C02 | AI engineering | 15 | 3 |
| C03 | AI-assisted development | 10 | 3 |
| C04 | Business and design thinking | 15 | 3 |
| C05 | Problem-solving | 10 | 3 |
| C06 | Deployment and quality | 15 | 3 |
| C07 | Ownership and execution | 10 | 4 |
| C08 | Business impact | 5 | 3 |
| C09 | Learning and collaboration | 5 | 5 |
| | **Total** | **100** | |

### C01 Engineering (weight 15)

**What to look for** (sub-skill, share within this competency):

- Programming and code comprehension (35%): Explains code logic, data flow and their own implementation.
- APIs, HTTP, databases and client-server (35%): Connects interface, API, validation and stored data.
- Architecture and integration decisions (30%): Explains components, dependencies and technology trade-offs.

| Rating | Description |
|---|---|
| 1 | Names tools or languages but cannot say how their own code or system worked. |
| 2 | Describes what the system does at a high level; data flow or their own part stays vague. |
| 3 | Explains how their part worked end to end, such as request to API to storage, with correct basics. |
| 4 | Explains their implementation and at least one design choice with its trade-off, such as sync vs async or SQL vs NoSQL. |
| 5 | Explains the design, why it beat an alternative, what broke or would break at scale, and how they checked it. |

**Example answers**

- **1:** "I used Python and FastAPI and MongoDB, it was a full stack project."
- **3:** "The React form posts to a FastAPI endpoint, we validate with Pydantic and save to Postgres, then return the ticket ID."
- **5:** "I moved embedding calls to a background queue because the API timed out above fifty requests a second. I compared it with batching inside the request, load-tested both, and p95 dropped from four seconds to six hundred milliseconds."

### C02 AI engineering (weight 15)

**What to look for** (sub-skill, share within this competency):

- LLMs, prompting, context and limitations (30%): Explains model behaviour, constraints and failure causes.
- RAG, embeddings and evaluation (35%): Explains retrieval, relevance, grounding and measurement; equivalent project-relevant AI fundamentals also count.
- Tool calling and structured integrations (35%): Explains controlled actions, structured data and integration boundaries.

| Rating | Description |
|---|---|
| 1 | Uses AI terms such as RAG, agents or fine-tuning without explaining what they did or why. |
| 2 | Describes the AI component's purpose but not how it behaved, failed or was measured. |
| 3 | Explains how the AI part worked, such as retrieval steps or prompt structure, but not why it was chosen or how it was evaluated. |
| 4 | Explains a failure or limitation of the model or retrieval and the specific change made to address it. |
| 5 | Explains the failure, why the fix works, the trade-off it introduced, and a measured before-and-after result. |

**Example answers**

- **1:** "I built a RAG chatbot using LangChain and OpenAI, it uses vector embeddings."
- **3:** "We chunk the documents, embed them, store them in a vector database, and pass the top five chunks into the prompt."
- **5:** "Dense search missed exact product codes, so I added BM25 and a cross-encoder reranker. It costs about eighty milliseconds, but precision on our labelled set went from sixty-eight to ninety-one percent."

### C03 AI-assisted development (weight 10)

**What to look for** (sub-skill, share within this competency):

- Tool and workflow adoption (35%): Concrete use of coding agents in planning or development.
- Code review and independent debugging (45%): Reviews diffs, understands failures, tests and corrects generated code.
- Context management and safe use (20%): Gives relevant context; protects secrets and sensitive data.

| Rating | Description |
|---|---|
| 1 | Says they use AI tools but gives no concrete use, or accepts generated code without checking it. |
| 2 | Gives a concrete use of a coding assistant but no review or testing step. |
| 3 | Describes using a coding assistant and checking its output, such as running tests or reading the diff. |
| 4 | Describes catching and fixing a specific wrong output, and how they give the tool good context. |
| 5 | Describes a deliberate workflow: context, review, tests, a caught failure, and keeping secrets or private data out of prompts. |

**Example answers**

- **1:** "I use ChatGPT for everything, it writes most of my code."
- **3:** "I use Copilot for boilerplate and I always run the tests before I commit what it wrote."
- **5:** "The agent's migration dropped a column default, which I caught in the diff review. Now I give it the schema file, ask for tests first, and never paste customer data or keys into the prompt."

### C04 Business and design thinking (weight 15)

**What to look for** (sub-skill, share within this competency):

- Problem and workflow comprehension (35%): Identifies the business problem, existing process and users.
- Requirement elicitation and user needs (35%): Clarifies constraints, exceptions and expected outcomes.
- Solution selection and trade-offs (30%): Compares alternatives; justifies an AI vs non-AI approach.

| Rating | Description |
|---|---|
| 1 | Describes only the technology; cannot say whose problem it solved. |
| 2 | Names the users or the problem in general terms, without the workflow or constraints. |
| 3 | Explains the problem, who had it and what the process was before. |
| 4 | Also explains constraints or edge cases learned from users, and why the chosen approach fit them. |
| 5 | Also explains alternatives considered, including a simpler or non-AI option, and why they were rejected. |

**Example answers**

- **1:** "It was a chatbot project using GPT-4."
- **3:** "Support agents spent ten minutes searching old tickets for each new one, so we built search over past resolutions for them."
- **5:** "Agents mostly needed exact error-code matches, so a keyword search would have covered seventy percent. We kept AI only for free-text tickets, after checking with three team leads what wrong answers would cost."

### C05 Problem-solving (weight 10)

**What to look for** (sub-skill, share within this competency):

- Structured diagnosis (40%): Separates symptoms from causes; isolates the failing stage.
- Hypothesis testing and evidence (35%): Questions assumptions; tests them with relevant data.
- Trade-off reasoning (25%): Explains a decision from constraints, risks and evidence.

| Rating | Description |
|---|---|
| 1 | Says the problem was fixed with no account of how the cause was found. |
| 2 | Describes trying fixes until one worked, without isolating the cause. |
| 3 | Describes narrowing the problem to a stage or component before fixing it. |
| 4 | Describes forming a hypothesis, testing it with data, and acting on the result. |
| 5 | Also describes ruling out alternatives and weighing the risks of the chosen fix. |

**Example answers**

- **1:** "There was a bug in retrieval, so I fixed it."
- **3:** "I checked each step and found the retriever returned the right documents, but the prompt was cutting them off."
- **5:** "I suspected chunk size, so I built a twenty-question test set, compared three sizes, and found it was actually missing keywords. Then I chose hybrid search over a bigger model because of latency limits."

### C06 Deployment and quality (weight 15)

**What to look for** (sub-skill, share within this competency):

- Deployment, CI/CD and monitoring (30%): Explains environments, release steps, logs and recovery.
- Testing, AI evaluation and failure handling (35%): Uses representative tests, edge cases and regression checks.
- Security, performance and maintainability (35%): Explains access controls, latency or cost, and sustainable code.

| Rating | Description |
|---|---|
| 1 | No mention of how the work was tested, released or kept running. |
| 2 | Mentions deploying or testing, without specifics. |
| 3 | Describes a concrete deployment and some testing, such as unit tests or a staging step. |
| 4 | Describes evaluation or regression checks for the AI part, or monitoring that caught a real issue. |
| 5 | Describes testing, monitoring and a security, latency or cost concern, and what they changed because of it. |

**Example answers**

- **1:** "It worked on my laptop and I showed it in the demo."
- **3:** "We deployed with Docker on a cloud VM and had unit tests for the API in GitHub Actions."
- **5:** "Every prompt change runs against a fifty-question regression set in CI. Logs showed p95 cost rising, so I cached embeddings, and the API key moved from the frontend to the server."

### C07 Ownership and execution (weight 10)

**What to look for** (sub-skill, share within this competency):

- Individual contribution and initiative (40%): Separates their own work from the team's; gives concrete deliverables.
- Delivery discipline and escalation (35%): Plans tasks, communicates blockers and escalates appropriately.
- Follow-through and learning from failure (25%): Tracks an issue to resolution and describes what they changed to prevent it.

| Rating | Description |
|---|---|
| 1 | Speaks only in terms of 'we' or describes waiting for instructions; no personal contribution is clear. |
| 2 | Names their own tasks, but only the ones that were assigned to them. |
| 3 | Describes taking responsibility for a clear deliverable and completing it. |
| 4 | Describes acting without being asked on an unclear problem, and flagging blockers early. |
| 5 | Also describes following the issue to resolution and a lasting change, such as a test, alert or process. |

**Example answers**

- **1:** "My team built the system and I helped wherever I was told."
- **3:** "I owned the evaluation script and delivered it in the first sprint."
- **5:** "Accuracy dropped in production, and nobody owned it, so I built an evaluation set over the weekend, isolated the failure and presented a fix on Monday. I also added a nightly check so it cannot happen silently again."

### C08 Business impact (weight 5)

**What to look for** (sub-skill, share within this competency):

- Baseline and metric validity (50%): Defines the metric, baseline, sample and how it was measured.
- Adoption, outcome and limitations (50%): Connects the work to usage, quality, time or cost; acknowledges limits.

| Rating | Description |
|---|---|
| 1 | Claims impact with no number, or a number they cannot explain. |
| 2 | Gives a number but cannot say how it was measured. |
| 3 | Gives a metric with a baseline, such as from X to Y. |
| 4 | Explains how the metric was measured, on what sample, and what it meant for users or the business. |
| 5 | Also acknowledges a limitation of the measurement or the result. |

**Example answers**

- **1:** "It improved efficiency a lot."
- **3:** "Response time for agents went from ten minutes to about three."
- **5:** "On two hundred labelled tickets, precision went from sixty-eight to ninety-one percent. Agents used it on about forty percent of tickets, but we never measured customer satisfaction, so the business effect is still unproven."

### C09 Learning and collaboration (weight 5)

**What to look for** (sub-skill, share within this competency):

- Self-driven learning applied to work (40%): A specific experiment or project and what was learned or applied.
- Peer contribution and collaboration (30%): Explains their contribution to shared work and knowledge exchange.
- Response to critical feedback (30%): Examines feedback, tests the concern and revises when justified.

| Rating | Description |
|---|---|
| 1 | No example, or describes feedback as something to defend against. |
| 2 | Says they accept feedback or like teamwork, without a real example. |
| 3 | Gives a real example of feedback or collaboration and what they did. |
| 4 | Describes checking whether the feedback was right before acting, and the change it led to. |
| 5 | Also describes what they learned or now do differently, or how they shared it with others. |

**Example answers**

- **1:** "I'm a team player and I always take feedback positively."
- **3:** "My lead said my code had no tests, so I added them before the merge."
- **5:** "A senior said my reranker would bottleneck under load. I asked for his benchmark, reproduced it, swapped to a distilled model that halved compute, and wrote a short note for the team on load-testing models."

## 5. Call plan: what each phase covers

| Phase | Name | Time | Targets |
|---|---|---|---|
| 1 | Etiquette and availability | 45 s | consent and availability |
| 2 | Logistics | 65 s | H01, H02, H03, H04, H05, H06 |
| 3 | Resume-backed technical skill | 170 s | C01, C02, C04, C05, C06, C08, C03 |
| 4 | Ownership and challenge perception | 65 s | C07, P06, P03 |
| 5 | Peers and critical feedback | 70 s | C09, P04 |
| 6 | Career direction and fit | 65 s | P02, P07, P01, H07 |
| | **Total** | **480 s** | |

Follow-ups: up to 2 in phase 3, 1 in other phases.

## 6. Logistics flags (not scored)

Role rules (demo): office Hinjawadi, Pune, hybrid, 3 days a week; CTC up to 20 LPA; notice up to 30 days; joining within 45 days; experience 12 to 36 months.

Each item is shown as **aligned / not aligned / conditional / not confirmed / N/A**. A missing answer is *not confirmed*, never *not aligned*.

| ID | Item | Question | Record |
|---|---|---|---|
| H01 | Education and experience | Confirm qualification, current role and relevant AI engineering experience. | Degree; total and relevant months; current employment. |
| H02 | Location and mobility | Where are you based, and can you work from the office? | City; onsite or hybrid acceptance; relocation date or conditions. |
| H03 | Working arrangement | Can you commit to the office days? | Schedule acceptance; specific constraints. |
| H04 | Compensation | What annual CTC do you expect? | INR amount or range, per year; fixed or total. |
| H05 | Notice period | What is your official notice period? Is early release possible? | Notice days; confirmed or conditional early release. |
| H06 | Joining availability | What is your earliest joining date? | Date or days from now; dependencies. |
| H07 | Role interest and commitment | What responsibilities and direction are you looking for? | Stated interest and conditions. Never a predicted tenure. |

## 7. Personal and professional alignment (notes only, not scored)

Team's preferred lean for P07: **impact**.

| ID | Dimension | Question | Record |
|---|---|---|---|
| P01 | Intrinsic motivation | Which parts of AI engineering do you enjoy most, and why? | Work interests and a supporting example. |
| P02 | Career aspirations | Where do you want to grow in the next two to three years? | Preferred direction and development priorities. |
| P03 | Self-awareness | What can you own on your own, and where do you need guidance? | Capabilities and development areas. |
| P04 | Personal values | What qualities do you value in peers? | Job-relevant standards and examples. |
| P05 | Workplace expectations | What do you expect from your manager and workplace? | Preferred autonomy, feedback and support. |
| P06 | Challenge perception | What motivates you when a technical problem is unclear? | Stated approach to uncertainty and setbacks. |
| P07 | Impact vs experimentation | When would you keep experimenting rather than ship? | Trade-off preference and practical reasoning, compared with the role's preferred lean. |
| P08 | Professional communication | Observed during the whole call. | Clarity, listening and explaining their work. Never accent, tone or speaking speed. |

## 8. Resume verification (status shown to HR)

| ID | Area | Probe |
|---|---|---|
| V01 | Professional project | What problem did it solve, and what did you personally build? |
| V02 | Personal project | Why did you build it, and what is working or deployed? |
| V03 | Reported impact | How did you calculate that improvement? |
| V04 | Consistency | Your resume says X and you mentioned Y. Could you clarify? (Never implies dishonesty.) |
| V05 | Verification status | Can you share an allowed artefact or demo later? |

Statuses: resume-reported, verbally confirmed, clarified, unresolved, independently verified, unavailable.
