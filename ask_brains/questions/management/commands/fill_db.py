import random
import uuid

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.hashers import make_password
from faker import Faker

from core.models import Profile
from questions.models import Answer, AnswerLike, Question, QuestionLike, Tag


fake = Faker('ru_RU')
BATCH_SIZE = 5000
TEST_PASSWORD = 'Test12345'


class Command(BaseCommand):
    help = 'Заполняет базу тестовыми данными'

    def add_arguments(self, parser):
        parser.add_argument('ratio', type=int)

    def handle(self, *args, **options):
        ratio = options['ratio']
        if ratio < 2:
            raise CommandError('ratio должен быть не меньше 2.')

        user_ids = self.create_users(ratio)
        tag_ids = self.create_tags(ratio)
        question_ids = self.create_questions(ratio * 10, user_ids, tag_ids)
        answer_ids = self.create_answers(ratio * 100, question_ids, user_ids)

        total_likes = ratio * 200
        question_likes_count = min(total_likes // 2, len(question_ids) * ratio)
        answer_likes_count = total_likes - question_likes_count

        self.create_likes(QuestionLike, 'question', question_ids, user_ids, question_likes_count)
        self.create_likes(AnswerLike, 'answer', answer_ids, user_ids, answer_likes_count)

        self.stdout.write(self.style.SUCCESS(
            f'Добавлено: пользователей — {ratio}, вопросов — {ratio * 10}, '
            f'ответов — {ratio * 100}, тегов — {ratio}, оценок — {total_likes}. '
            f'Пароль тестовых пользователей: {TEST_PASSWORD}'
        ))

    def create_users(self, count):
        self.stdout.write('Создание пользователей')
        ids = []
        for start in range(0, count, BATCH_SIZE):
            batch_count = min(BATCH_SIZE, count - start)
            users = [
                User(
                    username=f'{fake.user_name()[:130]}_{uuid.uuid4().hex[:12]}',
                    email=fake.email(),
                    password=make_password(TEST_PASSWORD),
                    is_active=True,
                )
                for _ in range(batch_count)
            ]
            created = User.objects.bulk_create(users, batch_size=BATCH_SIZE)
            Profile.objects.bulk_create(
                [Profile(user_id=user.pk) for user in created],
                batch_size=BATCH_SIZE,
            )
            ids.extend(user.pk for user in created)
        return ids

    def create_tags(self, count):
        self.stdout.write('Создание тегов')
        ids = []
        for start in range(0, count, BATCH_SIZE):
            batch_count = min(BATCH_SIZE, count - start)
            tags = [
                Tag(name=f'{fake.word()[:35]}_{uuid.uuid4().hex[:12]}')
                for _ in range(batch_count)
            ]
            created = Tag.objects.bulk_create(tags, batch_size=BATCH_SIZE)
            ids.extend(tag.pk for tag in created)
        return ids

    def create_questions(self, count, user_ids, tag_ids):
        self.stdout.write('Создание вопросов')
        question_ids = []
        through_model = Question.tags.through
        relations = []
        for start in range(0, count, BATCH_SIZE):
            batch_count = min(BATCH_SIZE, count - start)
            questions = [
                Question(
                    title=fake.sentence(nb_words=6)[:150],
                    text=fake.paragraph(nb_sentences=3)[:3000],
                    author_id=random.choice(user_ids),
                )
                for _ in range(batch_count)
            ]
            created = Question.objects.bulk_create(questions, batch_size=BATCH_SIZE)
            batch_ids = [question.pk for question in created]
            question_ids.extend(batch_ids)
            for question_id in batch_ids:
                for tag_id in random.sample(tag_ids, min(3, len(tag_ids))):
                    relations.append(through_model(question_id=question_id, tag_id=tag_id))
                if len(relations) >= BATCH_SIZE:
                    through_model.objects.bulk_create(relations, batch_size=BATCH_SIZE)
                    relations.clear()
        if relations:
            through_model.objects.bulk_create(relations, batch_size=BATCH_SIZE)
        return question_ids

    def create_answers(self, count, question_ids, user_ids):
        self.stdout.write('Создание ответов')
        answer_ids = []
        for start in range(0, count, BATCH_SIZE):
            batch_count = min(BATCH_SIZE, count - start)
            answers = [
                Answer(
                    question_id=random.choice(question_ids),
                    author_id=random.choice(user_ids),
                    text=fake.paragraph(nb_sentences=2)[:3000],
                )
                for _ in range(batch_count)
            ]
            created = Answer.objects.bulk_create(answers, batch_size=BATCH_SIZE)
            answer_ids.extend(answer.pk for answer in created)
        return answer_ids

    def create_likes(self, model, relation_field, object_ids, user_ids, total_count):
        self.stdout.write(f'Создание оценок: {model._meta.verbose_name_plural.lower()}')
        if total_count == 0:
            return
        capacity_per_object = len(user_ids)
        if total_count > len(object_ids) * capacity_per_object:
            raise CommandError(f'Недостаточно уникальных пар для создания {model._meta.verbose_name_plural.lower()}.')

        batch = []
        remaining = total_count
        for object_index, object_id in enumerate(object_ids):
            if remaining == 0:
                break
            count_for_object = min(capacity_per_object, remaining)
            first_user_index = (object_index * count_for_object) % len(user_ids)
            for offset in range(count_for_object):
                user_id = user_ids[(first_user_index + offset) % len(user_ids)]
                batch.append(model(
                    **{f'{relation_field}_id': object_id},
                    user_id=user_id,
                    value=random.choice((model.LIKE, model.DISLIKE)),
                ))
                if len(batch) >= BATCH_SIZE:
                    model.objects.bulk_create(batch, batch_size=BATCH_SIZE)
                    batch.clear()
            remaining -= count_for_object
        if batch:
            model.objects.bulk_create(batch, batch_size=BATCH_SIZE)
