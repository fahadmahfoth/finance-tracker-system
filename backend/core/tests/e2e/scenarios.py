"""
Test scenarios for different user types
"""
from decimal import Decimal
from datetime import date, timedelta
from core.tests.e2e.data_generator import FiveYearDataGenerator


class ScenarioGenerator:
    """Base class for scenario generators"""
    
    def __init__(self, user, start_date=None):
        self.user = user
        self.start_date = start_date or (date.today() - timedelta(days=365 * 5))
        self.generator = FiveYearDataGenerator(user, self.start_date)


class RecentGraduateScenario(ScenarioGenerator):
    """Scenario: متخرج جديد - Low income, high expenses, struggling"""
    
    def generate(self):
        """Generate data for recent graduate scenario"""
        # Year 1-2: Very low income, high expenses
        # Year 3-4: Gradual improvement
        # Year 5: Better position
        self.generator.generate_all_years()


class StableEmployeeScenario(ScenarioGenerator):
    """Scenario: موظف مستقر - Stable income, organized expenses"""
    
    def generate(self):
        """Generate data for stable employee scenario"""
        # Consistent income throughout
        # Well-managed expenses
        # Steady progress on goals
        self.generator.generate_all_years()


class EntrepreneurScenario(ScenarioGenerator):
    """Scenario: رائد أعمال - Variable income, multiple projects"""
    
    def generate(self):
        """Generate data for entrepreneur scenario"""
        # Highly variable income
        # Multiple projects
        # High risk, high reward
        self.generator.generate_all_years()


class InvestorScenario(ScenarioGenerator):
    """Scenario: مستثمر - Investment income, high risks"""
    
    def generate(self):
        """Generate data for investor scenario"""
        # Significant investment income
        # High variability
        # Long-term goals
        self.generator.generate_all_years()


class GradualSuccessScenario(ScenarioGenerator):
    """Scenario: نجاح تدريجي - From zero to success"""
    
    def generate(self):
        """Generate data for gradual success scenario"""
        # Start with nothing
        # Steady improvement each year
        # Major achievements in later years
        self.generator.generate_all_years()

