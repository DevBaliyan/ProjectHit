import sqlite3
import json
import difflib
import re

# Capture and keep each <imgd>...</imgd> block during splitting (case-insensitive, spans newlines)
IMGD_BLOCK_RE = re.compile(r'(<\s*imgd\s*>.*?</\s*imgd\s*>)', flags=re.IGNORECASE | re.DOTALL)
# Identify tokens that are exactly one <imgd>...</imgd> block (for safety)
IMGD_ONLY_RE = re.compile(r'^\s*<\s*imgd\s*>.*?</\s*imgd\s*>\s*$', flags=re.IGNORECASE | re.DOTALL)
# Collapse runs of whitespace in text segments
WS_RE = re.compile(r'\s+')


def normalise(s: str) -> str:
    """
    Return a canonical string where:
      - text outside <imgd>...</imgd> is lowercased, trimmed, and internal whitespace collapsed,
      - content inside <imgd>...</imgd> is preserved exactly.
    """
    if s is None:
        return ''
    parts = IMGD_BLOCK_RE.split(s)
    out = []
    for p in parts:
        if not p:
            continue
        if IMGD_ONLY_RE.fullmatch(p):
            out.append(p)  # preserve the exact tag and hash
        else:
            t = WS_RE.sub(' ', p)  # collapse whitespace
            t = t.strip().lower()  # trim + lowercase
            if t:
                out.append(t)
    return ' '.join(out)  # standardize spacing between pieces


def normalise(s: str) -> str:
    """
    Canonical string normalization:
      - Outside <imgd>...</imgd>: collapse *all* whitespace (incl. \n, \t, \u00A0) to single spaces,
        lowercase, trim.
      - Inside <imgd>...</imgd>: preserved exactly.
    """
    if s is None:
        return ''
    # Normalize all whitespace characters (including non-breaking spaces)
    s = re.sub(r'[\s\u00A0]+', ' ', s)

    parts = IMGD_BLOCK_RE.split(s)
    out = []
    for p in parts:
        if not p:
            continue
        if IMGD_ONLY_RE.fullmatch(p):
            out.append(p)  # preserve <imgd>...</imgd>
        else:
            t = WS_RE.sub(' ', p)  # collapse whitespace
            t = t.strip().lower()  # trim + lowercase
            if t:
                out.append(t)
    return ' '.join(out)


class DataManager:
    def __init__(self, db_name):
        self.conn = sqlite3.connect(db_name)
        self.createTables()

    def createTables(self):
        """Create tables for tests and questions if they don't exist."""
        cursor = self.conn.cursor()
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS tests
                       (
                           test_id
                           VARCHAR
                           PRIMARY
                           KEY,
                           test_name
                           TEXT
                           UNIQUE
                       )
                       ''')
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS questions
                       (
                           question_id
                           INTEGER
                           PRIMARY
                           KEY,
                           test_id
                           VARCHAR,
                           question
                           TEXT,
                           options
                           TEXT, -- Stored as JSON string
                           answer
                           TEXT,
                           FOREIGN
                           KEY
                       (
                           test_id
                       ) REFERENCES tests
                       (
                           test_id
                       )
                           )
                       ''')
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS questionsV2
                       (
                           question_id
                           VARCHAR
                           PRIMARY
                           KEY,
                           test_id
                           VARCHAR,
                           question
                           TEXT,
                           options
                           TEXT, -- Stored as JSON string
                           answer
                           TEXT,
                           FOREIGN
                           KEY
                       (
                           test_id
                       ) REFERENCES tests
                       (
                           test_id
                       )
                           )
                       ''')
        self.conn.commit()

    def addQuestionFromSummary(self, question, options, answer, test_id, test_name):
        if answer not in options:
            raise ValueError("Answer must be one of the options")

        cursor = self.conn.cursor()
        question, options, answer = normalise(question), list(map(normalise, options)), normalise(answer)

        # Get or create test_id
        cursor.execute("SELECT test_id FROM tests WHERE test_id = ?", (test_id,))
        row = cursor.fetchone()
        if row:
            test_id = row[0]
        else:
            cursor.execute("INSERT INTO tests (test_id, test_name) VALUES (?, ?)", (test_id, test_name,))
            # test_id = cursor.lastrowid
            print(f'Table {test_name} Added')

        # Check for duplicates and similar questions
        cursor.execute("SELECT question, options FROM questions WHERE test_id = ?", (test_id,))
        similar_questions = []
        options_set = set(options)

        for row in cursor.fetchall():
            db_question = row[0]
            db_options = json.loads(row[1])
            db_options_set = set(db_options)

            # Exact duplicate check
            # print(db_options_set, options_set)
            if normalise(db_question) == question and set(map(normalise, db_options_set)) == options_set:
                return False  # , "Exact duplicate found"

            # Similarity check with same options
            if db_options_set == options_set:
                similarity = difflib.SequenceMatcher(None, question.lower(), db_question.lower()).ratio()
                if similarity > 0.995:
                    similar_questions.append((db_question, similarity))

        if similar_questions:
            msg = "Similar questions with same options found:\n"
            for q, sim in similar_questions:
                msg += f"- {q} (similarity: {sim:.2f})\n"
            return False  # , msg

        # Add the question
        options_json = json.dumps(options)
        cursor.execute("INSERT INTO questions (test_id, question, options, answer) VALUES (?, ?, ?, ?)",
                       (test_id, question, options_json, answer))
        self.conn.commit()
        return True  # , f"Added"

    def findBestMatchingQuestion(self, question, options, test_id):
        cursor = self.conn.cursor()

        input_opts_set = set(options)

        cursor.execute(
            "SELECT question, options, answer FROM questions WHERE test_id = ?",
            (test_id,)
        )

        best_match = None
        best_similarity = 0.0

        for row in cursor.fetchall():
            db_question, db_options_json, db_answer = row
            db_options = json.loads(db_options_json)
            db_options_set = set(db_options)

            # Check if options match exactly (ignoring order)
            if db_options_set == input_opts_set:
                # Case 1: Perfect duplicate → return immediately
                if db_question.strip().lower() == question.strip().lower():
                    return db_question, db_options, db_answer

                # Case 2: Same options, different Q → find most similar
                similarity = difflib.SequenceMatcher(
                    None, question.lower(), db_question.lower()
                ).ratio()

                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = (db_question, db_options, db_answer)

        return best_match  # None if no matching options found

    def fetchQuestionExact(self, question, options):
        cursor = self.conn.cursor()
        cursor.execute("SELECT question, options, answer FROM questions")

        # Normalize given options
        given_opts_norm = [normalise(opt) for opt in options]

        for row in cursor.fetchall():
            db_question, db_options_json, db_answer = row

            # Parse JSON stored options
            try:
                db_opts_list = json.loads(db_options_json)
            except json.JSONDecodeError:
                continue  # skip broken records

            # Normalize DB options
            db_opts_norm = [normalise(opt) for opt in db_opts_list]

            # ✅ Check if all options match ignoring order + case
            if sorted(given_opts_norm) == sorted(db_opts_norm):
                print(db_answer)
                return {
                    "question": db_question,
                    "options": db_opts_list,
                    "correct": db_answer
                }

        return None

    def fetchAnswerRank(self, question, options):
        cursor = self.conn.cursor()
        cursor.execute("SELECT question, options, answer FROM questions")

        # Normalize given options
        given_opts_norm = [normalise(opt) for opt in options]

        for row in cursor.fetchall():
            db_question, db_options_json, db_answer = row

            # Parse JSON stored options
            try:
                db_opts_list = json.loads(db_options_json)
            except json.JSONDecodeError:
                continue  # skip broken records

            # Normalize DB options
            db_opts_norm = [normalise(opt) for opt in db_opts_list]

            # ✅ Check if all options match ignoring order + case
            if sorted(given_opts_norm) == sorted(db_opts_norm):
                print(given_opts_norm, db_opts_norm, db_answer)
                return given_opts_norm.index(normalise(db_answer))

    def fetchAnswerRank_(self, question, options):
        cursor = self.conn.cursor()
        cursor.execute("SELECT question, options, answer FROM questions")
        q_norm = normalise(question)
        given_opts_norm = [normalise(opt) for opt in options]
        norm_to_idx = {s: i for i, s in enumerate(given_opts_norm)}
        for db_question, db_options_json, db_answer in cursor.fetchall():
            try:
                db_opts_list = json.loads(db_options_json)
            except json.JSONDecodeError:
                continue
            db_opts_norm = [normalise(opt) for opt in db_opts_list]
            if sorted(given_opts_norm) == sorted(db_opts_norm) and normalise(db_question) == q_norm:
                ans_norm = normalise(db_answer)
                return norm_to_idx.get(ans_norm) + 1
        return None

    def close(self):
        """Close the database connection."""
        self.conn.close()


if __name__ == '__main__':
    dm = DataManager("Hitbull.db")

    q = "DIRECTIONS for the question: Solve the following question and mark the best possible option. After the division of a number successively by 3, 4, and 7, the remainders obtained are 2, 1 and 4 respectively. What will be the remainder if 84 divide the same number ?"
    o = ['80', '76', '41', '53']
    tid = 'Level 1: LPU Aptitude TestQuant'

    print(dm.fetchQuestionExact(q, o))
    print(dm.fetchAnswerRank(q, o))
    print(dm.fetchAnswerRank_(q, o))

    q = "Bearing this relationship in mind work out the following questions. AβB-C implies"
    o = ["AxB", "A+C", "B+C", "C\u00d7A"]
    result = dm.fetchAnswerRank_(q, o)


##    if result:
##        print("Best Match Question:", result["question"])
##        print("Options:", result["options"])
##        print("Correct Answer:", result['correct'])
##    else:
##        print("No match found")
##
##    result = dm.findBestMatchingQuestion(q, o, tid)
##    if result:
##        ques, opts, ans = result
##        print("Best Match Question:", ques)
##        print("Options:", opts)
##        print("Correct Answer:", ans)
##    else:
##        print("No match found")
##
##    dm.close()
##
##    print("Sample Output:")
##    conn = sqlite3.connect('Hitbull.db')
##    query = "SELECT * FROM questions WHERE question LIKE '%number successively by 3, 4, and 7%';"
##    cursor = conn.execute(query)
##    row = cursor.fetchone()
##    print(row)


##    def addQuestion(self, question, options, answer, test_id, test_name, question_id=None):
##        if answer not in options:
##            raise ValueError("Answer must be one of the options")
##
##        cursor = self.conn.cursor()
##
##        # Get or create test_id
##        cursor.execute("SELECT test_id FROM tests WHERE test_id = ?", (test_id,))
##        row = cursor.fetchone()
##        if row:
##            test_id = row[0]
##        else:
##            cursor.execute("INSERT INTO tests (test_id, test_name) VALUES (?, ?)", (test_id, test_name,))
##            # test_id = cursor.lastrowid
##            print('New Table Added')
##
##        # Check for duplicates and similar questions
##        cursor.execute("SELECT question, options FROM questionsV2 WHERE test_id = ?", (test_id,))
##        similar_questions = []
##        options_set = set(options)
##
##        for row in cursor.fetchall():
##            db_question = row[0]
##            db_options = json.loads(row[1])
##            db_options_set = set(db_options)
##
##            # Exact duplicate check
##            # print(db_options_set, options_set)
##            if db_question.lower() == question.lower() and db_options_set == options_set:
##                return False  # , "Exact duplicate found"
##
##            # Similarity check with same options
##            if db_options_set == options_set:
##                similarity = difflib.SequenceMatcher(None, question.lower(), db_question.lower()).ratio()
##                if similarity > 0.95:
##                    similar_questions.append((db_question, similarity))
##
##        if similar_questions:  # Change
##            msg = "Similar questions with same options found:\n"
##            for q, sim in similar_questions:
##                msg += f"- {q} (similarity: {sim:.2f})\n"
##            return False  # , msg
##
##        # Add the question
##        options_json = json.dumps(options)
##        if not question_id:
##            cursor.execute("INSERT INTO questionsV2 (test_id, question, options, answer) VALUES (?, ?, ?, ?)",
##                           (test_id, question, options_json, answer))
##        else:
##            cursor.execute(
##                "INSERT INTO questionsV2 (test_id, question_id, question, options, answer) VALUES (?, ?, ?, ?, ?)",
##                (test_id, question_id, question, options_json, answer))
##        self.conn.commit()
##        return True  # , f"Added"
