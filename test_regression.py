"""Published evaluation examples are regression tests after disclosure."""
from unittest import TestCase
from evaluation.measure import assess_questions, cases, result_for
from ledger import synthetic, reconcile
from assistant_local import ask


class PublicRegression(TestCase):
    def test_qa_citations(self):
        for name in ('questions.json', 'questions_fresh.json', 'questions_fresh_2.json'):
            with self.subTest(name=name):
                self.assertEqual([q for q in assess_questions(name) if not q['correct']], [])

    def test_expected_is_not_a_comparison(self):
        row = next(r for r in reconcile(synthetic()) if r['currency']=='USD')
        self.assertIn('Calculated closing', ask('What is the expected closing balance for this statement?',row,'en')['answer'])

    def test_bayes_on_published_sets(self):
        for name in ('holdout.json','holdout_fresh.json'):
            self.assertFalse(result_for('bayes',cases(name))['errors'])
