import os
import json
import logging
from ml.skill_normalizer import SkillNormalizer

logger = logging.getLogger(__name__)

class RoadmapKnowledgeBase:
    """
    Maintainable Learning Metadata & Skill Dependency Knowledge Base.
    Loads curated learning topics, practical challenges, prerequisites,
    and effort estimates from dataset/learning_knowledge_base.json.
    """
    _instance = None
    _kb_data = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(RoadmapKnowledgeBase, cls).__new__(cls)
            cls._instance._load_knowledge_base()
        return cls._instance

    def _load_knowledge_base(self):
        """Loads curated learning knowledge base from JSON file."""
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        kb_path = os.path.join(base_dir, 'dataset', 'learning_knowledge_base.json')

        if os.path.exists(kb_path):
            try:
                with open(kb_path, 'r', encoding='utf-8') as f:
                    self._kb_data = json.load(f)
                logger.info(f"Loaded {len(self._kb_data)} skills into Roadmap Knowledge Base.")
            except Exception as e:
                logger.error(f"Error loading learning knowledge base from {kb_path}: {e}")
                self._kb_data = {}
        else:
            logger.warning(f"Learning knowledge base file not found at {kb_path}")
            self._kb_data = {}

    def normalize_key(self, skill_name):
        """Normalizes skill token for dictionary lookup."""
        if not skill_name:
            return ""
        norm = SkillNormalizer.normalize_skill(skill_name)
        return norm.strip().lower()

    def get_skill_metadata(self, skill_name):
        """
        Retrieves learning metadata for a given skill.
        If skill has no guidance in KB, returns structured object with has_guidance=False.
        """
        if not self._kb_data:
            self._load_knowledge_base()

        key = self.normalize_key(skill_name)
        raw_name = str(skill_name).strip()

        # Direct match or alias match
        if key in self._kb_data:
            entry = self._kb_data[key].copy()
            entry['has_guidance'] = True
            raw_prereqs = entry.get('prerequisites', [])
            canonical_prereqs = []
            for p in raw_prereqs:
                p_key = self.normalize_key(p)
                p_entry = self._kb_data.get(p_key, {})
                canonical_prereqs.append(p_entry.get('skill_name', p.title()))
            entry['prerequisites'] = canonical_prereqs
            return entry

        # Fallback for unknown / unannotated skills
        return {
            'skill_name': raw_name,
            'category': 'Technical',
            'prerequisites': [],
            'stage': 'Foundations',
            'level': 'Intermediate',
            'estimated_effort': 'Self-paced',
            'estimated_hours': 10,
            'description': 'Learning guidance for this skill is not yet available.',
            'topics': [],
            'practice': '',
            'has_guidance': False
        }

    def get_prerequisites(self, skill_name):
        """Returns list of prerequisite skill names for given skill."""
        meta = self.get_skill_metadata(skill_name)
        prereqs = meta.get('prerequisites', [])
        # Format prerequisites with canonical names if known
        canonical_prereqs = []
        for p in prereqs:
            p_meta = self.get_skill_metadata(p)
            canonical_prereqs.append(p_meta.get('skill_name', p.title()))
        return canonical_prereqs

    def get_learning_topics(self, skill_name):
        """Returns list of curated learning topics."""
        meta = self.get_skill_metadata(skill_name)
        return meta.get('topics', [])

    def get_practice_challenge(self, skill_name):
        """Returns practical project / exercise challenge."""
        meta = self.get_skill_metadata(skill_name)
        return meta.get('practice', '')

    def get_all_skills(self):
        """Returns list of all registered skill keys in knowledge base."""
        if not self._kb_data:
            self._load_knowledge_base()
        return list(self._kb_data.keys())
