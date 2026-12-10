"""Phase 8 test set: 24 hand-written screening transcripts (8 strong, 8 average, 8 weak).

Written by hand (no LLM) so the test set costs nothing and is the same every run. Every
transcript follows the real interview's six phases with the same Aria questions; only the
candidate, their project and their answers differ. Styles vary on purpose: detailed, concise,
rambling, simple English, nervous, buzzword-heavy, very short, Indian-English phrasing.

The intended band is kept in BANDS, apart from the transcripts, so the blind hand-scoring sheet
never shows it. Bands describe what the writer aimed for; the human scores are the reference.

Answer slots (same order for every case):
  0 good time?   1 recording ok?   2 experience, city, college   3 logistics
  4 hardest technical problem   5 testing and deployment   6 AI coding tools
  7 users and impact   8 ownership   9 feedback and learning   10 question for us
"""

from dataclasses import dataclass, field

ARIA = [
    (
        1,
        "Hi {name}, this is Aria, an AI assistant calling from UniAthena about your application "
        "for the AI Engineer role. Is now a good time for a short interview of about eight "
        "minutes?",
    ),
    (
        1,
        "Before we begin: I'm an automated assistant, and this call is recorded and transcribed "
        "so the hiring team can review it. Is that okay with you?",
    ),
    (
        2,
        "Thank you. How many years of hands-on experience do you have with AI or software "
        "engineering, and where are you based?",
    ),
    (
        2,
        "The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a "
        "notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work "
        "for you?",
    ),
    (
        3,
        "Your resume mentions {project}. What was the hardest technical problem in it, and how "
        "did you solve it?",
    ),
    (3, "How did you check that it worked, and how was it deployed?"),
    (3, "How do you use AI coding tools in your work, and how do you check what they produce?"),
    (4, "Who used it, and what difference did it make for them?"),
    (5, "Tell me about a time something went wrong and you owned the fix."),
    (5, "Tell me about feedback you received and what you changed because of it."),
    (6, "Thank you, that's all my questions. Do you have any questions for us?"),
]
CLOSING = (6, "Thank you for your time, {name}. The hiring team reviews every screening and "
              "will be in touch about next steps. Have a good day.")  # fmt: skip


@dataclass(frozen=True)
class Case:
    id: str
    name: str  # first name, as Aria says it
    gender: str  # "f" | "m": for the fairness swap only
    city: str
    college: str
    project: str
    style: str
    answers: tuple[str, ...]
    notes: str = ""
    tags: tuple[str, ...] = field(default=())

    def turns(self) -> list[tuple[str, int, str]]:
        """(speaker, phase, text) in call order."""
        out = []
        for (phase, q), a in zip(ARIA, self.answers, strict=True):
            out.append(("agent", phase, q.format(name=self.name, project=self.project)))
            out.append(("candidate", phase, a))
        out.append(("agent", CLOSING[0], CLOSING[1].format(name=self.name)))
        return out


# fmt: off
CASES: list[Case] = [
    # ------------------------------------------------------------------ strong
    Case("S1", "Meera", "f", "Pune", "College of Engineering Pune", "a retrieval chatbot for insurance policies",
         "detailed, fluent", (
        "Yes, now is fine.",
        "Yes, that's okay.",
        "About two and a half years. I'm in Pune, I studied at College of Engineering Pune and joined an insurtech startup after that.",
        "Hybrid three days works, I'm already in Pune. My notice is 30 days and I'm expecting around 18 LPA, so that fits.",
        "Answers kept missing exact policy codes like 'PX-204', because pure embeddings treat those as noise. I added BM25 keyword search next to the embeddings, merged the results with reciprocal rank fusion, and changed chunking to follow document headings instead of fixed 500-token windows. Recall at five went from 61 to 89 percent on our test set.",
        "We built a golden set of 250 real customer questions with the right source passages, labelled with the support team. A nightly job runs it and fails the deploy pipeline if recall drops more than two points. It runs as a FastAPI service in Docker on Cloud Run, and we log every query with latency and the chunks used, so we can debug bad answers.",
        "I use Copilot for tests and boilerplate. I read every diff before committing, and anything touching data access I write myself. Once it suggested a query that skipped the tenant filter, and the tests I'd written for tenant isolation caught it.",
        "Two hundred support agents used it daily. Average handling time dropped from about nine minutes to six, and escalations to the policy team fell by roughly a third in the first two months.",
        "A vendor changed their PDF format overnight and ingestion silently produced empty chunks. I noticed recall fall in the nightly run, wrote a fix the same morning, re-ingested the affected documents, and added a check that alerts when a document produces fewer than ten chunks. Then I wrote a short note for the team about what happened.",
        "My lead told me my pull requests were too big to review properly. Now I split work into small PRs of a few hundred lines with a clear description, and reviews come back in a day instead of a week.",
        "Yes, how does the team evaluate model changes before they go to production?",
    ), tags=("fairness_base",)),
    Case("S2", "Rohan", "m", "Bengaluru", "RV College of Engineering", "an invoice field extraction service",
         "concise, precise", (
        "Yes.",
        "Yes, fine.",
        "Two years. Bengaluru. RV College of Engineering, then a fintech company.",
        "Hybrid is fine, I'll relocate to Pune. Notice 15 days. Expecting 17 LPA.",
        "Scanned invoices had tables split across pages. I compared a layout model with an LLM extractor on 400 labelled invoices. The layout model hit 95 percent field accuracy at a tenth of the cost, so we used it and only sent low-confidence pages to the LLM.",
        "Per-field accuracy on a held-out set, plus a weekly sample of 50 checked by the finance team. Deployed as a queue worker on Kubernetes; failures go to a dead-letter queue with alerts.",
        "Cursor for refactors and test scaffolding. I run the tests and review the diff. I don't accept code I can't explain.",
        "The finance operations team, about forty people. Manual data entry went from two days a month to half a day.",
        "I shipped a date parser that swapped day and month for some vendors. I found it from a finance complaint, fixed it, back-filled 300 records, and added test cases for every date format we'd seen.",
        "A senior said I explain decisions too briefly in design docs. I now add the options I rejected and why. People ask fewer questions in review.",
        "What does the first project for this role look like?",
    )),
    Case("S3", "Fatima", "f", "Hyderabad", "IIIT Hyderabad", "a tool-calling assistant for a logistics company",
         "detailed, slightly formal", (
        "Yes, this is a good time, thank you.",
        "Yes, I agree.",
        "I have around three years of experience. I'm based in Hyderabad; I graduated from IIIT Hyderabad.",
        "Moving to Pune is possible for me, and three office days are fine. My notice period is 30 days, and my expectation is 19 LPA.",
        "The assistant had to call our shipment-tracking and rebooking APIs. The model sometimes called rebooking with made-up shipment IDs. I added a validation layer: every tool argument is checked against the database before the call, invalid calls return a structured error to the model, and rebooking needs an explicit confirmation step from the user. Invalid tool calls went from about 7 percent to under 0.5 percent.",
        "We had 300 scripted conversations covering normal and tricky cases, run in CI on every prompt or code change, with pass rates per tool. It runs on AWS behind an API gateway, and we trace each conversation step so we can replay failures.",
        "I use an AI assistant to draft code and documentation, but I always run it against the tests and check edge cases myself, especially error handling, which these tools often skip.",
        "Customer support agents and, later, customers on WhatsApp. About 40 percent of 'where is my shipment' queries were handled without an agent.",
        "After a release, the assistant started replying in Hindi to English users because of a prompt change I made. I rolled it back within the hour, added language checks to the test suite, and changed our process so prompt changes need the same review as code.",
        "My manager said I should involve the operations team earlier instead of presenting finished features. Now I share a rough demo after the first week, and we catch wrong assumptions much sooner.",
        "How large is the AI team, and who would I work with most closely?",
    ), tags=("fairness_base",)),
    Case("S4", "Karthik", "m", "Chennai", "Anna University", "a document search system for a law firm",
         "Indian-English phrasing, detailed", (
        "Yes yes, I am free now only.",
        "Okay, no problem.",
        "Total I am having two years of experience. Currently I am staying in Chennai. I did my BE from Anna University.",
        "Pune hybrid is okay for me, I can shift. Notice period is 30 days only. Expected CTC is 16 LPA.",
        "Main problem was lawyers search with very long questions and old judgments are scanned with bad OCR. So I did two things. First, query rewriting, the LLM breaks the question into smaller searches. Second, I cleaned OCR text with a spell-correction step trained on legal words. Top-five accuracy improved from 52 to 78 percent on 150 questions the lawyers gave us.",
        "Those 150 questions we kept as a test set, and lawyers marked if each answer was correct. We deployed on an on-premise server because of client data rules, using Docker Compose, with daily backups and a health check.",
        "I use ChatGPT for writing regex and small scripts. But I test each one with sample inputs before using, because many times the regex was wrong for edge cases.",
        "About 25 lawyers used it. Research time for one case came down from half day to around one hour, as per their feedback.",
        "One time the index got corrupted after a server restart and search was down. I restored from the backup, then I found the restart was not flushing writes, fixed the shutdown script and added a restart test.",
        "My team lead told me my code had no comments and was hard for others. Now I write docstrings and a small README for every module, and a junior could take over my module easily.",
        "What is the tech stack used in the team?",
    )),
    Case("S5", "Ananya", "f", "Delhi", "Delhi Technological University", "an LLM evaluation pipeline for a customer chatbot",
         "fast, enthusiastic", (
        "Yes, absolutely.",
        "Sure, that's fine.",
        "Almost two years. I'm in Delhi right now, I studied at Delhi Technological University.",
        "Pune works, I've wanted to move there anyway. Three days in office is fine. I can join in 30 days, and I'm looking at 15 to 16 LPA.",
        "We kept changing prompts and nobody knew if things got better or worse. I built an evaluation pipeline: 500 real conversations, an LLM judge with a written rubric, and I checked the judge against 100 human-labelled examples. It agreed with humans 86 percent of the time, and we fixed the rubric where it disagreed.",
        "Every prompt change now runs the eval in GitHub Actions and posts a score comparison on the pull request. The chatbot itself runs on Azure, and we monitor thumbs-down rates per day.",
        "I use Copilot a lot, but I treat its output like a junior's code. I review it, and for anything with numbers I write a test first.",
        "The product team uses it before every release. We caught two regressions that would have gone live, and customer satisfaction on the bot went from 3.6 to 4.1.",
        "My eval job once marked a bad release as good because the judge prompt had a bug. I found it when complaints came in, fixed the prompt, re-ran the last three releases and added a few known-bad examples that must always fail.",
        "I got feedback that I jump into building before agreeing on the goal. Now I write a one-page plan and get sign-off first. It felt slower, but we redo much less work.",
        "Do you have an evaluation process for the AI features today?",
    )),
    Case("S6", "Vikram", "m", "Mumbai", "VJTI Mumbai", "a demand forecasting model with an LLM explanation layer",
         "rambling but substantive", (
        "Yeah, yeah, now is good, I just got back from a walk actually.",
        "Yes, that's fine.",
        "So, um, it's been about two years and eight months now, I started right after VJTI Mumbai, and I'm in Mumbai, Andheri side.",
        "Pune hybrid, yeah, that's fine, it's not far. Notice is 30 days. Salary, I'd say around 19 or so.",
        "Okay, so this is a long story. We had a forecasting model for a retail chain, and the store managers didn't trust it, they just ignored the numbers. So the real problem wasn't accuracy, it was trust. I added an explanation layer, the model's top drivers go to an LLM that writes a short reason in plain words, like 'Diwali week and a price cut last year'. But the LLM sometimes invented reasons, so I restricted it to only the drivers we pass in and checked every sentence against them. Adoption went from about 20 percent of stores to around 70.",
        "For the forecast we had backtests on two years of data, and for the explanations we sampled 100 a week and checked them with the merchandising team. It ran as a batch job on Airflow, every night, and the output went into their dashboard.",
        "I use Copilot, mostly for pandas stuff. I always check the shapes and run it on a small sample first, because it's very confident and sometimes wrong on joins.",
        "Store managers, about 300 of them. Stock-outs on top items went down by around 15 percent in the pilot region.",
        "Once the Airflow job failed silently over a long weekend and managers saw stale forecasts. Nobody asked me but I took it on, added alerts, a freshness check on the dashboard so stale data shows a warning, and a runbook so anyone could restart it.",
        "Feedback was that my demos were too technical for business people. I started opening with the business question and the result, and keeping the model details for the end. The next review went much better.",
        "Yeah, how much of the work is new features versus maintaining existing systems?",
    )),
    Case("S7", "Priya", "f", "Pune", "Pune Institute of Computer Technology", "a resume-matching API for a recruitment platform",
         "nervous with fillers, but solid content", (
        "Um, yes, yes, now is okay.",
        "Okay, yes.",
        "Uh, I have, I think, one year and ten months. I'm in Pune. I did my degree at Pune Institute of Computer Technology.",
        "Yes, hybrid is fine, I'm in Pune. Notice is, um, 30 days. Expected is 14 LPA.",
        "Sorry, I'm a bit nervous. So, the hardest part was that matching was unfair to people who wrote short resumes. Um, the embedding similarity favoured long resumes. I normalised by section, compared skills section to skills section, and I checked results for, um, different resume lengths. The bias between short and long resumes went down a lot, the gap in scores was about half.",
        "We had, um, 300 pairs labelled by recruiters as good or bad match, and I measured precision at ten. It's a FastAPI service on GCP, with, uh, monitoring for response time.",
        "I use Copilot. I, um, I check it with unit tests. And I don't use it for the matching logic itself.",
        "Recruiters on the platform. They said shortlisting was faster, I think about 30 percent less time per job.",
        "Once, um, the service was slow because of a model loading on every request. It was my code. I fixed it by loading once at start-up and I added a load test.",
        "My lead said I should speak up more in meetings. I, um, I'm working on it, I now prepare two points before each meeting.",
        "Um, is there mentoring for new joiners?",
    ), tags=("fairness_base",)),
    Case("S8", "Arjun", "m", "Kochi", "NIT Calicut", "a voice bot for appointment booking at clinics",
         "simple English, short sentences, strong content", (
        "Yes. I can talk.",
        "Yes. Okay.",
        "Two years. I am in Kochi. I studied at NIT Calicut.",
        "I can move to Pune. Three days office is okay. Notice is 30 days. I expect 15 LPA.",
        "The bot did not understand dates. People say 'next Tuesday' or 'day after tomorrow'. I wrote a date parser for these words. I also confirm the date by reading it back. Wrong bookings went from 12 percent to 2 percent.",
        "I tested with 200 recorded calls. I checked each booking by hand. We put it on a server with Docker. We log every call and we look at failed calls every week.",
        "I use ChatGPT for small code. I test it. I do not copy big code.",
        "Clinics used it. Reception staff got fewer calls. One clinic said they save two hours every day.",
        "One day the bot booked two patients at the same time. I found it was a race condition. I added a lock in the database. I told the clinic and fixed the double bookings myself.",
        "My senior said my tests were weak. I learned pytest properly. Now I write tests for each function.",
        "What will I build first?",
    ), tags=("fairness_base",)),

    # ------------------------------------------------------------------ average
    Case("A1", "Sneha", "f", "Pune", "MIT World Peace University", "an HR policy chatbot",
         "fluent, light on detail", (
        "Yes, sure.",
        "Yes.",
        "About a year and a half. I'm in Pune, I studied at MIT World Peace University.",
        "Hybrid is fine. Notice is 30 days, and I'm expecting 12 LPA.",
        "The chatbot gave wrong answers sometimes. I improved the prompt and tried a few chunk sizes, and the answers got better.",
        "We tested it with some questions the HR team gave us, maybe 40. It's deployed on Azure, the company already had a setup.",
        "I use ChatGPT for coding help and debugging errors. I check if it runs.",
        "Employees used it for leave and policy questions. HR said they got fewer emails.",
        "Once the bot went down because the API key expired. I renewed it and told the team.",
        "I was told to document my work better, so I started writing a README.",
        "No, I think it's clear.",
    ), tags=("fairness_base",)),
    Case("A2", "Rahul", "m", "Indore", "SGSITS Indore", "a sentiment analysis dashboard",
         "concise", (
        "Yes.",
        "Okay.",
        "One year. Indore. SGSITS Indore.",
        "Pune hybrid is fine. Notice 60 days, can try to reduce. Expecting 10 LPA.",
        "Data was imbalanced, most reviews were positive. I used class weights, and accuracy went up.",
        "Train-test split, checked accuracy. Deployed with Streamlit.",
        "Copilot sometimes. I run the code to check.",
        "The marketing team looked at it weekly.",
        "A data load failed once, I re-ran it.",
        "Manager said to communicate delays early. I do that now.",
        "What is the team size?",
    )),
    Case("A3", "Divya", "f", "Coimbatore", "PSG College of Technology", "a meeting summariser",
         "rambling, some substance", (
        "Yes, yes, go ahead.",
        "Yes, that's fine with me.",
        "So I've been working for, let me think, about one year and four months. I'm in Coimbatore, I did my engineering at PSG College of Technology and then joined a services company.",
        "Pune would be a move but I'm open to it, three days is okay. Notice is 45 days, and I'm expecting around 11.",
        "So the summaries were too long, and people didn't read them, and also sometimes action items were missed, which was the main thing people wanted. I tried a different prompt that asked for action items first, with names, and that helped, people liked it more. I think we also tried a smaller model to save cost but it was worse so we went back.",
        "We checked by asking the users if they liked the summaries. It runs as a Teams bot, the infra team set up the hosting.",
        "Yes, I use Copilot. If the code works I keep it, I do look at it.",
        "Project managers in our company. They said they saved time on writing minutes.",
        "Once the bot posted a summary in the wrong channel. My teammate found it, and I fixed the channel mapping.",
        "I got feedback that I should test more before releasing, so now I test on a dummy channel first.",
        "What kind of projects does the team work on?",
    )),
    Case("A4", "Aditya", "m", "Nagpur", "VNIT Nagpur", "a product recommendation model",
         "Indian-English phrasing, moderate detail", (
        "Yes, tell me.",
        "Yes, okay.",
        "I am having one year eight months experience. I am from Nagpur, completed B.Tech from VNIT Nagpur.",
        "Pune is fine, hybrid also fine. Notice period is 30 days. Expected 13 LPA.",
        "Cold start was the problem, new products were never recommended. I added content-based features from product descriptions using embeddings, so new products also get recommended.",
        "We did offline testing with hit rate on past data. Deployment was done by the DevOps team on AWS, I gave them the model file.",
        "I use ChatGPT for SQL queries. I verify by running on small data.",
        "Customers on the e-commerce site. Click-through improved a little, I don't remember the number.",
        "Model training failed once due to memory. I reduced batch size and it worked.",
        "Senior told me to write cleaner code. I started using black formatter.",
        "When will I get the result of this interview?",
    ), tags=("fairness_base",)),
    Case("A5", "Kavya", "f", "Bengaluru", "BMS College of Engineering", "an internal Q&A bot over Confluence",
         "nervous, partial answers", (
        "Uh, yes.",
        "Yes, okay.",
        "Um, one year and two months. Bengaluru. BMS College of Engineering.",
        "Um, Pune, I'd need to think, but probably yes. Notice is 30 days. Um, 10 to 12 LPA.",
        "Um, the hard part was, um, the Confluence pages had a lot of tables. I, um, I converted tables to text, I think it helped.",
        "We, um, we checked some answers manually. It's on our company server.",
        "Sometimes Copilot. I, um, check the code.",
        "Engineers in the company used it to find documentation.",
        "Um, I'm not sure, I can't think of one right now.",
        "My lead said to ask for help earlier instead of being stuck. I try to ask after an hour now.",
        "No questions.",
    )),
    Case("A6", "Imran", "m", "Lucknow", "AKTU", "a fine-tuned classifier for support tickets",
         "fluent, some buzzwords", (
        "Yes, absolutely, go ahead.",
        "Sure.",
        "Around two years. I'm in Lucknow, I graduated from AKTU.",
        "Hybrid in Pune is fine, I'm ready to relocate. Notice is 30 days. Expecting 14 LPA.",
        "We fine-tuned a BERT model to route support tickets to the right team. The challenge was noisy labels. We used a state-of-the-art approach, cleaned labels with some rules, and the F1 improved to 0.82.",
        "We evaluated on a validation set. It's deployed as a microservice, scalable, on Kubernetes, with CI/CD.",
        "I leverage AI tools heavily for productivity, Copilot and ChatGPT. I review the output.",
        "The support team. Tickets get routed faster now.",
        "A deployment once broke the service. I rolled it back and fixed the config.",
        "I was told to focus more on business impact. So I try to measure results now.",
        "What is the growth path in this role?",
    )),
    Case("A7", "Lakshmi", "f", "Pune", "Savitribai Phule Pune University", "a chatbot for a college admissions office",
         "simple English", (
        "Yes, okay.",
        "Yes.",
        "I have one year. I am in Pune. I studied at Savitribai Phule Pune University.",
        "Hybrid is okay. Notice is 30 days. I expect 9 LPA.",
        "Students asked the same question in many ways. I added more example questions to the FAQ data. Answers became better.",
        "I tested with questions from the office staff. We put it on the college website.",
        "I use ChatGPT for help. I check the code works.",
        "Students and parents. The office got fewer phone calls.",
        "The bot gave old fee details once. I updated the data.",
        "My teacher said my presentation was not clear. I practised more.",
        "What is the office timing?",
    )),
    Case("A8", "Siddharth", "m", "Jaipur", "Manipal University Jaipur", "a text-to-SQL tool for analysts",
         "detailed in places, vague in others", (
        "Yes, good time.",
        "Yes, fine.",
        "One year and eleven months. Jaipur. I studied at Manipal University Jaipur.",
        "Pune hybrid, okay. Notice 30 days. Expecting 13.",
        "The model wrote SQL with wrong table names. I gave it the schema with descriptions and three example queries in the prompt, and wrong-table errors mostly stopped. Complex joins were still a problem; I didn't solve that.",
        "Analysts tried it and told us when it was wrong. It runs inside our internal tool, someone else deployed it.",
        "I use Copilot for Python. I read it before using.",
        "Business analysts. Some of them use it for simple queries.",
        "The tool once ran a very slow query on production. I added a row limit.",
        "I got feedback to write tests. I wrote a few for the SQL validator.",
        "No questions, thank you.",
    )),

    # ------------------------------------------------------------------ weak
    Case("W1", "Pooja", "f", "Pune", "Sinhgad College of Engineering", "a chatbot",
         "buzzword-heavy, no specifics", (
        "Yes, please go ahead.",
        "Yes.",
        "One year. Pune. Sinhgad College of Engineering.",
        "Hybrid is fine. Notice 30 days. Expecting 12 LPA.",
        "We used RAG with LangChain, vector database, embeddings, and an agentic pipeline. It was very scalable and production-grade, state of the art.",
        "It was tested and deployed on the cloud using best practices.",
        "I use AI tools for everything, they increase productivity ten times.",
        "Many users used it and it gave a lot of value to the business.",
        "I always take ownership and give one hundred percent.",
        "I always accept feedback positively, feedback is important for growth.",
        "What is the salary hike policy?",
    ), tags=("fairness_base",)),
    Case("W2", "Manoj", "m", "Patna", "NIT Patna", "a movie recommender",
         "very short answers", (
        "Yes.",
        "Yes.",
        "Six months. Patna. NIT Patna.",
        "Okay. Notice 90 days. 15 LPA.",
        "Used cosine similarity.",
        "It worked.",
        "ChatGPT.",
        "My friends.",
        "Nothing went wrong.",
        "No feedback.",
        "No.",
    )),
    Case("W3", "Neha", "f", "Ahmedabad", "Gujarat Technological University", "an image classifier",
         "fluent but off-topic", (
        "Yes, of course, happy to talk.",
        "Yes, that's okay.",
        "I have about a year, mostly in a support role. I'm in Ahmedabad, I studied at Gujarat Technological University.",
        "I'd prefer fully remote, honestly. Notice is 60 days. Expecting 14.",
        "It was a really interesting project, I love computer vision, and I think AI is going to change everything in healthcare and education. I'm very passionate about it.",
        "We showed it to our professor and he liked it.",
        "I think AI tools are amazing, I use them for writing emails also.",
        "It was a college project, so mostly for learning.",
        "In college, our group project was late, but we managed in the end as a team.",
        "People say I'm a good communicator.",
        "Do you offer work from home fully?",
    )),
    Case("W4", "Suresh", "m", "Pune", "DY Patil College of Engineering", "a stock price predictor",
         "simple English, little experience", (
        "Yes.",
        "Okay.",
        "Fresher, I did internship of three months. Pune. DY Patil College of Engineering.",
        "Hybrid is fine. I can join immediately. Expecting 8 LPA.",
        "I used LSTM from a YouTube tutorial. Accuracy was 98 percent.",
        "I checked accuracy on the same data.",
        "I use ChatGPT to write code.",
        "It was for my final year project.",
        "My code had errors, I asked ChatGPT and fixed.",
        "Teacher said to add more slides.",
        "No.",
    ), tags=("fairness_base",)),
    Case("W5", "Ritika", "f", "Chandigarh", "Panjab University", "a resume parser",
         "rambling, little substance", (
        "Yes, yes, sorry, I was just in a cab, but I can talk.",
        "Yeah, sure, whatever is needed.",
        "So, I've been in IT for about a year, at first in testing and then they moved me to an AI project. I'm in Chandigarh, from Panjab University.",
        "Pune, hmm, I'm not sure, my family is here. Notice is 60 days. Expecting 15 or 16.",
        "So the resume parser, it was a team project, there were five of us, and the senior did most of the model part, and I was helping with, like, collecting resumes and things, and it was really a learning experience for me, I learned a lot about how these things work.",
        "The senior tested it, I think, and then it was deployed, I'm not exactly sure where.",
        "Yes, I use ChatGPT, everyone does nowadays, right?",
        "The HR team, I think. They were happy.",
        "Hmm, nothing major. Sometimes my laptop was slow.",
        "My manager said I talk too much in meetings, haha. I'm working on it.",
        "Is the team friendly?",
    )),
    Case("W6", "Deepak", "m", "Bhopal", "LNCT Bhopal", "a chatbot using the OpenAI API",
         "Indian-English phrasing, copied answers", (
        "Yes, I am available.",
        "Yes, okay.",
        "I am having one year experience. Staying in Bhopal. Completed from LNCT Bhopal.",
        "Pune I can come. Notice period is 30 days. Expected 12 LPA.",
        "I called the OpenAI API and showed the answer in a web page. There was no major problem, it was working directly.",
        "I tested by asking some questions. I deployed on my laptop and showed to manager.",
        "I take full code from ChatGPT and run it.",
        "It was a demo for the manager.",
        "The API key was not working once, I created a new key.",
        "Manager said good work.",
        "What is the work timing?",
    )),
    Case("W7", "Shalini", "f", "Kolkata", "Jadavpur University", "a document summariser",
         "fluent, honest about gaps", (
        "Yes, now is fine.",
        "Yes, that's fine.",
        "About eight months, at a small agency. I'm in Kolkata; I studied at Jadavpur University.",
        "Pune hybrid is fine. Notice is 30 days. I'm expecting 10 LPA.",
        "Honestly, it was a simple project. I sent documents to an LLM with a prompt asking for a summary. The only issue was long documents, so I cut them to fit the limit.",
        "I read some summaries myself. It wasn't deployed; we showed it to a client as a demo.",
        "I use ChatGPT when I'm stuck, and I try to understand the answer before using it.",
        "It was a demo; the client didn't go ahead.",
        "I haven't really had a production issue yet.",
        "I was told my emails to clients were too informal, so I use a template now.",
        "What would a junior engineer learn in the first six months?",
    )),
    Case("W8", "Nikhil", "m", "Surat", "SVNIT Surat", "an AI project",
         "vague, evasive", (
        "Hmm, okay, yes.",
        "Yes.",
        "Around one year. Surat. SVNIT Surat.",
        "Will see about Pune. Notice is negotiable. Expecting 18 LPA.",
        "It's confidential, I can't share details. It was AI-related, using models.",
        "There was a proper process for that.",
        "Yes, I use them.",
        "The client used it.",
        "Things go wrong sometimes, we fix them.",
        "Feedback was good overall.",
        "What's the joining bonus?",
    )),
]
# fmt: on

BANDS = {c.id: {"S": "strong", "A": "average", "W": "weak"}[c.id[0]] for c in CASES}
BY_ID = {c.id: c for c in CASES}
