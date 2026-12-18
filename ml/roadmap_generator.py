import logging
from collections import defaultdict, deque
from database.db import Database
from ml.skill_gap import SkillGapAnalyzer
from ml.roadmap_knowledge_base import RoadmapKnowledgeBase
from ml.skill_normalizer import SkillNormalizer
from utils.career_fallback import load_fallback_careers, load_fallback_career_skills

logger = logging.getLogger(__name__)

# Canonical Stage Definitions & Mappings
STAGE_DEFINITIONS = [
    {
        'stage_number': 1,
        'stage_name': 'STAGE 1 — FOUNDATIONS & PREREQUISITES',
        'short_name': 'Foundations & Prerequisites',
        'keywords': ['Foundations', 'Programming', 'Core Programming', 'Database', 'Tools', 'Networking', 'Professional Skills', 'Quality Assurance']
    },
    {
        'stage_number': 2,
        'stage_name': 'STAGE 2 — FRAMEWORKS & CORE TECHNOLOGIES',
        'short_name': 'Frameworks & Core Technologies',
        'keywords': ['Core Technologies & Frameworks', 'Framework', 'Web Development', 'Mobile Development', 'AI & Data Science', 'Business Intelligence']
    },
    {
        'stage_number': 3,
        'stage_name': 'STAGE 3 — ADVANCED ARCHITECTURE, APIS & SPECIALIZATION',
        'short_name': 'Advanced Architecture & APIs',
        'keywords': ['Advanced Development & APIs', 'API Development', 'Architecture', 'Security', 'Data Science']
    },
    {
        'stage_number': 4,
        'stage_name': 'STAGE 4 — DEPLOYMENT, DEVOPS & CLOUD',
        'short_name': 'Deployment, DevOps & Cloud',
        'keywords': ['Deployment & DevOps', 'DevOps', 'Cloud Computing']
    }
]

class RoadmapGenerator:
    """
    Personalized Learning Roadmap Engine.
    Generates tailored, dependency-ordered learning roadmaps based on
    actual skill gaps, career requirements (Required vs Preferred),
    and prerequisite relationships.
    """

    def __init__(self):
        self.kb = RoadmapKnowledgeBase()
        self.analyzer = SkillGapAnalyzer()

    def _determine_stage(self, skill_name, meta):
        """Maps skill to one of the 4 canonical learning stages."""
        kb_stage = meta.get('stage', '').strip()
        kb_cat = meta.get('category', '').strip()

        # Check explicit stage hint from knowledge base
        for stage_def in STAGE_DEFINITIONS:
            if stage_def['keywords'][0].lower() in kb_stage.lower() or kb_stage.lower() in stage_def['stage_name'].lower():
                return stage_def['stage_number'], stage_def['stage_name']

        # Fallback based on category
        for stage_def in STAGE_DEFINITIONS:
            if any(kw.lower() == kb_cat.lower() for kw in stage_def['keywords']):
                return stage_def['stage_number'], stage_def['stage_name']

        # Default to Stage 1 Foundations
        return 1, STAGE_DEFINITIONS[0]['stage_name']

    def _topological_sort_skills(self, skill_items):
        """
        Orders missing skill items topologically based on prerequisite dependencies
        while prioritizing HIGH (Required) over MEDIUM (Preferred) skills.
        """
        if not skill_items:
            return []

        item_map = {item['normalized_name']: item for item in skill_items}
        all_norm_names = set(item_map.keys())

        # Build in-degrees and adjacency graph for target skills
        adj = defaultdict(list)
        in_degree = {name: 0 for name in all_norm_names}

        for name, item in item_map.items():
            prereqs = item.get('prerequisites', [])
            for p in prereqs:
                norm_p = SkillNormalizer.normalize_skill(p).strip().lower()
                if norm_p in all_norm_names and norm_p != name:
                    adj[norm_p].append(name)
                    in_degree[name] += 1

        # Priority queue / sorted bucket based on:
        # 1. in_degree == 0
        # 2. Stage number (earlier stage first)
        # 3. Priority (HIGH / is_required=True before MEDIUM / is_required=False)
        # 4. Importance weight descending
        def sort_key(name):
            it = item_map[name]
            prio_val = 0 if it.get('is_required') else 1
            stage_num = it.get('stage_number', 1)
            imp = -it.get('importance', 3)
            return (stage_num, prio_val, imp, name)

        ready_queue = [name for name in all_norm_names if in_degree[name] == 0]
        ready_queue.sort(key=sort_key)

        ordered_names = []
        while ready_queue:
            curr = ready_queue.pop(0)
            ordered_names.append(curr)

            for neighbor in adj[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    ready_queue.append(neighbor)
            ready_queue.sort(key=sort_key)

        # Append any remaining items in case of cyclic dependencies
        for name in all_norm_names:
            if name not in ordered_names:
                ordered_names.append(name)

        return [item_map[name] for name in ordered_names]

    def generate_roadmap(self, user_id, career_id):
        """
        Main Engine Method: Generates a personalized learning roadmap for a candidate and target career.
        
        Algorithm:
        1. Load target career and its requirements (Required vs Preferred).
        2. Load candidate normalized skills.
        3. Identify actual skill gaps (exclude satisfied/known skills).
        4. Distinguish Required (HIGH priority) vs Preferred (MEDIUM priority).
        5. Map prerequisite dependencies & satisfied prerequisites.
        6. Topologically order skills to construct prerequisite learning paths.
        7. Group into logical, dynamic stages.
        8. Attach learning topics, practice projects, and effort estimates.
        9. Persist roadmap in database preserving completed status.
        10. Return structured roadmap.
        """
        # 1. Load Career Role Info
        if Database.check_connection():
            career = Database.get_career_by_id(career_id)
            career_skills = Database.get_career_skills(career_id)
        else:
            all_c = load_fallback_careers()
            career = next((c for c in all_c if c['id'] == career_id), None)
            career_skills = load_fallback_career_skills(career['career_name']) if career else []

        if not isinstance(career, dict):
            return {
                'error': 'Career role not found',
                'career_id': career_id,
                'career_name': 'Unknown Career',
                'total_skills': 0,
                'completed_skills': 0,
                'completion_percentage': 0.0,
                'phases': [],
                'nodes': []
            }

        career_name = career.get('career_name', 'Target Role')
        roadmap_title = f"Personalized Learning Roadmap for {career_name}"

        # 2. Retrieve Candidate Skills Map
        candidate_map = self.analyzer.get_candidate_skill_levels(user_id)

        # 3. Analyze Requirements and Filter Gaps
        skill_items_raw = []
        seen_canonical = set()

        if not isinstance(career_skills, list):
            career_skills = []

        for req in career_skills:
            raw_name = req.get('skill_name', '').strip()
            norm_name = SkillNormalizer.normalize_skill(raw_name).strip().lower()

            # Canonical deduplication
            if not norm_name or norm_name in seen_canonical:
                continue
            seen_canonical.add(norm_name)

            skill_id = req.get('skill_id', 0)
            importance = req.get('importance', 3)
            min_level_str = (req.get('minimum_level') or 'Intermediate').strip()
            min_num_level = 2
            if min_level_str.lower() == 'beginner': min_num_level = 1
            elif min_level_str.lower() == 'advanced': min_num_level = 3
            elif min_level_str.lower() == 'expert': min_num_level = 4

            user_num_level = candidate_map.get(norm_name, 0)
            is_req_flag = int(req.get('is_required', 1)) == 1 or req.get('requirement_type') == 'Required'

            # User already satisfies this skill requirement -> omit from missing learning roadmap
            if user_num_level >= min_num_level:
                continue

            # Load metadata from learning knowledge base
            meta = self.kb.get_skill_metadata(raw_name)
            stage_num, stage_name = self._determine_stage(raw_name, meta)

            # Check prerequisites satisfaction
            prereqs = meta.get('prerequisites', [])
            sat_prereqs = [p for p in prereqs if candidate_map.get(SkillNormalizer.normalize_skill(p).lower(), 0) >= 1]
            unsat_prereqs = [p for p in prereqs if p not in sat_prereqs]

            # Priority assignment
            if is_req_flag:
                priority = 'HIGH'
                reason = f"Required core skill for {career_name}"
            else:
                priority = 'MEDIUM'
                reason = f"Preferred/recommended skill for {career_name}"

            initial_status = 'In Progress' if user_num_level > 0 else 'Not Started'
            canonical_prereqs = self.kb.get_prerequisites(raw_name)

            skill_items_raw.append({
                'skill_id': skill_id,
                'skill_name': meta.get('skill_name', raw_name),
                'normalized_name': norm_name,
                'skill_category': meta.get('category', req.get('skill_category', 'Technical')),
                'is_required': is_req_flag,
                'priority': priority,
                'priority_badge': priority,
                'reason': reason,
                'importance': importance,
                'target_level': min_level_str,
                'user_num_level': user_num_level,
                'req_num_level': min_num_level,
                'status': initial_status,
                'prerequisites': canonical_prereqs,
                'prerequisites_satisfied': sat_prereqs,
                'prerequisites_pending': unsat_prereqs,
                'prerequisites_str': ", ".join(canonical_prereqs) if canonical_prereqs else "",
                'stage_number': stage_num,
                'stage_name': stage_name,
                'phase_name': stage_name,
                'estimated_effort': meta.get('estimated_effort', '10–15 hours'),
                'estimated_hours': meta.get('estimated_hours', 12),
                'description': meta.get('description', ''),
                'topics': meta.get('topics', []),
                'practice': meta.get('practice', ''),
                'has_guidance': meta.get('has_guidance', True),
                'resources': []
            })

        # 4. Handle Case where Candidate has 100% Skill Coverage
        if not skill_items_raw:
            return {
                'career_id': career_id,
                'career_name': career_name,
                'title': roadmap_title,
                'total_skills': 0,
                'completed_skills': 0,
                'completion_percentage': 100.0,
                'estimated_duration_weeks': 0,
                'phases': [],
                'nodes': [],
                'notice': f'You already possess all required and preferred skills for {career_name}! No further learning roadmap required.'
            }

        # 5. Topologically Order Skills
        ordered_skills = self._topological_sort_skills(skill_items_raw)

        # 6. Assign Step Numbers & Group into Stages
        stages_dict = defaultdict(list)
        for idx, item in enumerate(ordered_skills, 1):
            item['step_number'] = idx
            stages_dict[item['stage_name']].append(item)

        ordered_stages = []
        for s_def in STAGE_DEFINITIONS:
            s_name = s_def['stage_name']
            if s_name in stages_dict and stages_dict[s_name]:
                ordered_stages.append({
                    'stage_number': s_def['stage_number'],
                    'stage_name': s_name,
                    'short_name': s_def['short_name'],
                    'nodes': stages_dict[s_name]
                })

        # Handle any stage not matching canonical names
        for s_name, nodes in stages_dict.items():
            if not any(st['stage_name'] == s_name for st in ordered_stages):
                ordered_stages.append({
                    'stage_number': len(ordered_stages) + 1,
                    'stage_name': s_name,
                    'short_name': s_name,
                    'nodes': nodes
                })

        # 7. Save to Database & Restore Saved Progress
        if Database.check_connection():
            Database.save_roadmap(user_id, career_id, roadmap_title, ordered_skills)
            db_roadmap = Database.get_user_roadmap(user_id, career_id)
            if db_roadmap:
                return db_roadmap

        # Fallback local calculation when database unavailable
        total_cnt = len(ordered_skills)
        completed_cnt = sum(1 for n in ordered_skills if n.get('status') == 'Completed')
        comp_pct = round((completed_cnt / total_cnt * 100.0) if total_cnt > 0 else 0.0, 1)
        total_hours = sum(n.get('estimated_hours', 10) for n in ordered_skills)

        return {
            'career_id': career_id,
            'career_name': career_name,
            'title': roadmap_title,
            'total_skills': total_cnt,
            'completed_skills': completed_cnt,
            'completion_percentage': comp_pct,
            'estimated_duration_weeks': max(2, int(total_hours / 10)),
            'phases': ordered_stages,
            'stages': ordered_stages,
            'nodes': ordered_skills
        }
