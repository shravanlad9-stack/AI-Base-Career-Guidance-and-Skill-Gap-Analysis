import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.roadmap_generator import RoadmapGenerator

class TestLearningRoadmap(unittest.TestCase):

    def setUp(self):
        self.generator = RoadmapGenerator()

    def test_roadmap_generation(self):
        roadmap = self.generator.generate_roadmap(user_id=1, career_id=10)
        self.assertIsNotNone(roadmap)
        self.assertIn('career_id', roadmap)
        self.assertIn('career_name', roadmap)
        self.assertIn('total_skills', roadmap)
        self.assertIn('phases', roadmap)
        self.assertIn('nodes', roadmap)
        
        nodes = roadmap['nodes']
        self.assertGreater(len(nodes), 0)
        
        node_1 = nodes[0]
        self.assertIn('skill_name', node_1)
        self.assertIn('status', node_1)
        self.assertIn('resources', node_1)

if __name__ == '__main__':
    unittest.main()
