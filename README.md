# Finance Tracker System

تطبيق لإدارة المالية الشخصية بواجهتين عربية وإنجليزية. يضم تتبع الدخل والمصروفات والميزانيات والأهداف، وإدارة الفواتير والاشتراكات والأصول والديون، والتقارير المالية واستيراد البيانات وتصديرها.

تستخدم الواجهة Next.js وReact وTypeScript. تستخدم واجهة API إطارَي Django وDjango REST Framework مع SQLite للتطوير المحلي.

## التشغيل المحلي

تحتاج إلى Python 3.11 وNode.js 24 مع npm. نفّذ أوامر كل قسم في طرفية مستقلة.

### الباك إند

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

تُنشئ الهجرات قاعدة محلية فارغة. احتفظ بمفتاح Django نفسه بين عمليات التشغيل إذا أردت إبقاء الجلسات الحالية صالحة. تتوفر وثائق API التفاعلية على [Swagger](http://localhost:8000/api/docs/).

### الواجهة

```bash
cd frontend
npm ci --legacy-peer-deps
cp .env.local.example .env.local
npm run dev
```

افتح [التطبيق](http://localhost:3000) وأنشئ حسابك من واجهة التسجيل. لمعرفة طريقة تفعيل تسجيل الدخول عبر Google، راجع [إعداد Firebase](frontend/FIREBASE_SETUP.md).

### البيانات التجريبية

على قاعدة تطوير، شغّل الأمر التالي باسم حساب تجريبي مخصص. يعيد الأمر إنشاء الحساب عند استخدام اسم موجود، فاختر اسمًا مختلفًا عن أي حساب تريد الاحتفاظ ببياناته.

```bash
cd backend
source .venv/bin/activate
python manage.py create_demo_user --username quarterly-demo
```

يحسب هذا الأمر التقارير الربع سنوية من قيود الدخل والمصروفات في كل فترة.

## الاختبارات

نفّذ اختبارات الباك إند من طرفية إعداد Django، واختبارات الواجهة بعد تثبيت اعتمادياتها.

```bash
# backend/
python -m pip install -r requirements-test.txt
python -m pytest

# frontend/
npm test
```

## تشغيل خدمات التطوير عبر Docker

يمكن تشغيل الواجهة والباك إند وRedis وخدمات Celery عبر Docker Compose. احفظ مفتاح Django محليًا واستخدمه في الجلسة التي تشغّل فيها Compose.

```bash
export DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
docker compose up --build
```

## الرخصة

المشروع مرخّص وفق [MIT](LICENSE).
