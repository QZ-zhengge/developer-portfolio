"""
测试脚本
运行测试: python test_app.py
"""
import unittest
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User
from app.models.resume import ResumeAnalysis
from app.models.paper import PaperAnalysis


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SECRET_KEY = 'CHANGE_ME'
    UPLOAD_FOLDER_RESUME = '/tmp/test_resumes'
    UPLOAD_FOLDER_PAPER = '/tmp/test_papers'


class BasicTests(unittest.TestCase):
    """基础测试"""
    
    def setUp(self):
        """测试前准备"""
        self.app = create_app('testing')
        self.app.config.from_object(TestConfig)
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
    
    def tearDown(self):
        """测试后清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_index_page(self):
        """测试首页"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'SoftCup', response.data)
    
    def test_register_page(self):
        """测试注册页面"""
        response = self.client.get('/auth/register')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'注册', response.data)
    
    def test_login_page(self):
        """测试登录页面"""
        response = self.client.get('/auth/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'登录', response.data)
    
    def test_user_registration(self):
        """测试用户注册"""
        response = self.client.post('/auth/register', data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'CHANGE_ME',
            'confirm_password': 'CHANGE_ME'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        
        with self.app.app_context():
            user = User.query.filter_by(username='testuser').first()
            self.assertIsNotNone(user)
            self.assertEqual(user.email, 'test@example.com')
    
    def test_user_login(self):
        """测试用户登录"""
        # 先创建用户
        with self.app.app_context():
            user = User(username='testuser', email='test@example.com', password='CHANGE_ME')
            db.session.add(user)
            db.session.commit()
        
        # 测试登录
        response = self.client.post('/auth/login', data={
            'username': 'testuser',
            'password': 'CHANGE_ME'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
    
    def test_api_docs_page(self):
        """测试 API 文档页面"""
        response = self.client.get('/api-docs')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'API', response.data)


class APITests(unittest.TestCase):
    """API 测试"""
    
    def setUp(self):
        """测试前准备"""
        self.app = create_app('testing')
        self.app.config.from_object(TestConfig)
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            # 创建测试用户
            user = User(username='testuser', email='test@example.com', password='CHANGE_ME')
            db.session.add(user)
            db.session.commit()
    
    def tearDown(self):
        """测试后清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def login(self):
        """辅助方法：登录"""
        return self.client.post('/auth/login', data={
            'username': 'testuser',
            'password': 'CHANGE_ME'
        }, follow_redirects=True)
    
    def test_api_stats(self):
        """测试统计 API"""
        self.login()
        response = self.client.get('/api/v1/stats')
        self.assertEqual(response.status_code, 200)
        
        import json
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('resume', data['data'])
        self.assertIn('paper', data['data'])
    
    def test_api_resumes_list(self):
        """测试简历列表 API"""
        self.login()
        response = self.client.get('/api/v1/resumes')
        self.assertEqual(response.status_code, 200)
        
        import json
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('items', data['data'])
    
    def test_api_papers_list(self):
        """测试论文列表 API"""
        self.login()
        response = self.client.get('/api/v1/papers')
        self.assertEqual(response.status_code, 200)
        
        import json
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('items', data['data'])


def run_tests():
    """运行所有测试"""
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试
    suite.addTests(loader.loadTestsFromTestCase(BasicTests))
    suite.addTests(loader.loadTestsFromTestCase(APITests))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 返回测试结果
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
