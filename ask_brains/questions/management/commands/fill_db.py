import random
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from faker import Faker
from questions.models import Question, Answer, Tag, QuestionLike, AnswerLike

fake = Faker('ru_RU')
BATCH_SIZE = 10000


class Command(BaseCommand):
    help = 'Заполняет базу тестовыми данными'

    def add_arguments(self, parser):
        parser.add_argument('ratio', type=int, help='Коэффициент заполнения')

    def handle(self, *args, **options):
        ratio = options['ratio']

        self.stdout.write('Создание пользователей')
        users = [
            User(username=fake.user_name(), email=fake.email())
            for _ in range(ratio)
        ]
        User.objects.bulk_create(users, ignore_conflicts=True, batch_size=BATCH_SIZE)
        user_ids = list(User.objects.values_list('id', flat=True)[:ratio])

        self.stdout.write('Создание тегов...')
        tags = [Tag(name=fake.word()) for _ in range(ratio)]
        Tag.objects.bulk_create(tags, ignore_conflicts=True, batch_size=BATCH_SIZE)
        tag_ids = list(Tag.objects.values_list('id', flat=True)[:ratio])

        self.stdout.write('Создание вопросов')
        questions = [
            Question(
                title=fake.sentence(nb_words=6),
                text=fake.paragraph(nb_sentences=3),
                author_id=random.choice(user_ids),
            )
            for _ in range(ratio * 10)
        ]
        Question.objects.bulk_create(questions, batch_size=BATCH_SIZE)
        question_ids = list(Question.objects.values_list('id', flat=True))

        self.stdout.write('Добавление тегов к вопросам')
        tag_relations = []
        for q_id in question_ids:
            selected = random.sample(tag_ids, min(3, len(tag_ids)))
            for t_id in selected:
                tag_relations.append(Question.tags.through(question_id=q_id, tag_id=t_id))
        Question.tags.through.objects.bulk_create(tag_relations, ignore_conflicts=True, batch_size=BATCH_SIZE)

        self.stdout.write('Создание ответов')
        answers = [
            Answer(
                question_id=random.choice(question_ids),
                author_id=random.choice(user_ids),
                text=fake.paragraph(nb_sentences=2),
            )
            for _ in range(ratio * 100)
        ]
        Answer.objects.bulk_create(answers, batch_size=BATCH_SIZE)
        answer_ids = list(Answer.objects.values_list('id', flat=True))

        self.stdout.write('Создание лайков вопросов')
        q_likes = [
            QuestionLike(
                question_id=random.choice(question_ids),
                user_id=random.choice(user_ids),
                value=random.choice([1, -1]),
            )
            for _ in range(ratio * 200)
        ]
        QuestionLike.objects.bulk_create(q_likes, ignore_conflicts=True, batch_size=BATCH_SIZE)

        self.stdout.write('Создание лайков ответов')
        a_likes = [
            AnswerLike(
                answer_id=random.choice(answer_ids),
                user_id=random.choice(user_ids),
                value=random.choice([1, -1]),
            )
            for _ in range(ratio * 200)
        ]
        AnswerLike.objects.bulk_create(a_likes, ignore_conflicts=True, batch_size=BATCH_SIZE)

        self.stdout.write(self.style.SUCCESS('База заполнена!'))