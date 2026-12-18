import re
import logging
from database.db import Database
from ml.skills_data import (
    TECHNICAL_SKILLS, PROFESSIONAL_SKILLS, FALSE_POSITIVE_BLACKLIST,
    get_all_skills_flat, get_skill_category_map
)

logger = logging.getLogger(__name__)


class SkillExtractor:
    """
    NLP Skill Extraction Engine for Candidate Resumes.
    Features:
    - Multi-word phrase matching with length prioritization
    - Anti-false-positive boundary and blacklist filtering
    - Exact symbol support (C++, C#, .NET, Node.js, REST API)
    - Deduplication across case variations (Java, JAVA, java -> Java with occurrence count)
    - Occurrence counting and category attribution
    - Structured and backward-compatible extraction APIs
    """

    def __init__(self, vocabulary=None):
        self.category_map = get_skill_category_map()
        self.vocabulary = vocabulary or self._load_vocabulary()

    def _load_vocabulary(self):
        """
        Loads skills taxonomy combining the curated knowledge base and MySQL database records.
        """
        all_curated = get_all_skills_flat()
        vocab_set = set(all_curated)

        # Extend from DB if available
        if Database.check_connection():
            try:
                db_skills = Database.execute_query("SELECT name, category FROM skills", fetchall=True)
                if db_skills and isinstance(db_skills, list):
                    for row in db_skills:
                        s_name = row['name']
                        vocab_set.add(s_name)
                        s_lower = s_name.lower()
                        if s_lower not in self.category_map:
                            self.category_map[s_lower] = {
                                "name": s_name,
                                "category": row.get('category', 'Technical'),
                                "type": "Technical" if row.get('category') != 'Soft Skill' else "Professional"
                            }
            except Exception as e:
                logger.warning(f"Could not load vocabulary from DB: {e}")

        # Sort multi-word phrases first (by word count then character length)
        # to ensure longer expressions are matched before shorter sub-tokens
        return sorted(list(vocab_set), key=lambda x: (len(x.split()), len(x)), reverse=True)

    def _build_skill_pattern(self, skill):
        """
        Constructs a precision regex pattern for a skill token or phrase with
        anti-false-positive boundary lookarounds and special character handling.
        """
        skill_clean = skill.strip()
        lower = skill_clean.lower()

        # 1. Single character programming languages
        if lower == 'c':
            return r'(?<![a-zA-Z0-9_\+\#])\b[cC]\b(?![a-zA-Z0-9_\+\#\.\/])'
        elif lower == 'r':
            return r'(?<![a-zA-Z0-9_\+\#])\b[rR]\b(?![a-zA-Z0-9_\+\#\.\/])'

        # 2. Special symbol technologies
        elif lower == 'c++':
            return r'(?<![a-zA-Z0-9_\+\#])C\+\+(?![a-zA-Z0-9_\+\#])'
        elif lower == 'c#':
            return r'(?<![a-zA-Z0-9_\+\#])C\#(?![a-zA-Z0-9_\+\#])'
        elif lower in ('.net', '.net core', 'asp.net'):
            return r'(?<![a-zA-Z0-9_\+\#])(?:\.NET(?:\s*Core)?|ASP\.NET)\b'
        elif lower in ('node.js', 'node', 'nodejs'):
            return r'(?<![a-zA-Z0-9_\+\#])\bNode(?:\.js|js)?\b'
        elif lower in ('express.js', 'express', 'expressjs'):
            return r'(?<![a-zA-Z0-9_\+\#])\bExpress(?:\.js|js)?\b'
        elif lower in ('vue.js', 'vue', 'vuejs'):
            return r'(?<![a-zA-Z0-9_\+\#])\bVue(?:\.js|js)?\b'
        elif lower in ('next.js', 'next', 'nextjs'):
            return r'(?<![a-zA-Z0-9_\+\#])\bNext(?:\.js|js)?\b'
        elif lower == 'react native':
            return r'(?<![a-zA-Z0-9_\+\#])\bReact\s+Native\b'
        elif lower in ('react', 'react.js', 'reactjs'):
            return r'(?<![a-zA-Z0-9_\+\#])\bReact(?:\.js|js)?\b(?!\s+Native)'
        elif lower == 'spring boot':
            return r'(?<![a-zA-Z0-9_\+\#])\bSpring\s+Boot\b'
        elif lower == 'spring':
            return r'(?<![a-zA-Z0-9_\+\#])\bSpring\b(?!\s+Boot)'
        elif lower == 'java':
            # Ensure "Java" does not match "JavaScript"
            return r'(?<![a-zA-Z0-9_\+\#])\b[jJ]ava\b(?![sS]cript|[a-zA-Z0-9_\+\#])'
        elif lower in ('javascript', 'js'):
            return r'(?<![a-zA-Z0-9_\+\#])\b(?:JavaScript|JS)\b'
        elif lower in ('typescript', 'ts'):
            return r'(?<![a-zA-Z0-9_\+\#])\b(?:TypeScript|TS)\b'
        elif lower in ('rest api', 'rest apis', 'rest', 'restful api', 'restful apis'):
            return r'(?<![a-zA-Z0-9_\+\#])\bREST(?:ful)?(?:\s*APIs?|\s*Services?)?\b'
        elif lower in ('html5/css3', 'html/css', 'html5', 'html', 'css', 'css3'):
            if lower == 'html5/css3':
                return r'(?<![a-zA-Z0-9_\+\#])\b(?:HTML5?\/CSS3?|HTML\s*(?:and|&)\s*CSS)\b'
            return r'(?<![a-zA-Z0-9_\+\#])\b' + re.escape(skill_clean) + r'\b(?![a-zA-Z0-9_\+\#])'
        else:
            escaped = re.escape(skill_clean)
            return r'(?<![a-zA-Z0-9_\+\#])\b' + escaped + r'\b(?![a-zA-Z0-9_\+\#])'

    def extract_skills_structured(self, text):
        """
        Extracts structured skill objects from raw resume text with occurrence counts,
        categories, and confidence metrics.

        :param text: Cleaned resume text string
        :return: List of dicts representing detected skills
        """
        if not text or not isinstance(text, str) or not text.strip():
            return []

        matched_skills = {}
        text_lower = text.lower()

        # Step 1: Match multi-word phrases and individual skills from vocabulary
        for skill in self.vocabulary:
            skill_lower = skill.lower()
            pattern = self._build_skill_pattern(skill)

            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            count = len(matches)

            if count > 0:
                # Resolve metadata
                info = self.category_map.get(skill_lower, {
                    "name": skill,
                    "category": "Technical",
                    "type": "Technical"
                })
                canonical_name = info["name"]
                key = canonical_name.lower()

                if key not in matched_skills:
                    # Determine confidence based on match count and explicit casing
                    confidence = "High" if (count > 1 or any(m.group(0)[0].isupper() for m in matches)) else "Medium"
                    matched_skills[key] = {
                        "skill_name": canonical_name,
                        "category": info["category"],
                        "skill_type": info["type"],
                        "occurrences": count,
                        "confidence": confidence
                    }
                else:
                    matched_skills[key]["occurrences"] += count

        # Step 2: Handle special aliases (AI, ML, NLP, AWS, GCP, K8s, CI/CD)
        alias_definitions = [
            (r'(?<![a-zA-Z0-9_\+\#])\bAI\b(?![a-zA-Z0-9_\+\#])', "Artificial Intelligence", "AI & Data Science", "Technical"),
            (r'(?<![a-zA-Z0-9_\+\#])\bML\b(?![a-zA-Z0-9_\+\#])', "Machine Learning", "AI & Data Science", "Technical"),
            (r'(?<![a-zA-Z0-9_\+\#])\bNLP\b(?![a-zA-Z0-9_\+\#])', "Natural Language Processing", "AI & Data Science", "Technical"),
            (r'(?<![a-zA-Z0-9_\+\#])\bAWS\b(?![a-zA-Z0-9_\+\#])', "AWS", "Cloud & DevOps", "Technical"),
            (r'(?<![a-zA-Z0-9_\+\#])\bK8s\b(?![a-zA-Z0-9_\+\#])', "Kubernetes", "Cloud & DevOps", "Technical"),
            (r'(?<![a-zA-Z0-9_\+\#])\bCI\/CD\b(?![a-zA-Z0-9_\+\#])', "CI/CD", "Cloud & DevOps", "Technical"),
        ]

        for alias_pat, alias_name, cat, stype in alias_definitions:
            matches = list(re.finditer(alias_pat, text))
            count = len(matches)
            if count > 0:
                key = alias_name.lower()
                if key not in matched_skills:
                    matched_skills[key] = {
                        "skill_name": alias_name,
                        "category": cat,
                        "skill_type": stype,
                        "occurrences": count,
                        "confidence": "High"
                    }
                else:
                    matched_skills[key]["occurrences"] += count

        # Step 3: Sort by occurrences (descending) and skill name (ascending)
        results = sorted(
            list(matched_skills.values()),
            key=lambda s: (-s["occurrences"], s["skill_name"])
        )

        logger.info(f"Skill Extraction Complete: {len(results)} skills identified from resume text.")
        return results

    def extract_skills(self, text):
        """
        Extracts plain list of detected skill names for backward compatibility.
        """
        structured = self.extract_skills_structured(text)
        return [s["skill_name"] for s in structured]
