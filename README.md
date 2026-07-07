# Doc-Agent-POC

LLM 기반 인터랙티브 문서 작성 및 편집 가능한 포맷(DOCX, HWPX, PDF) 내보내기 에이전트 시스템 POC입니다.

## 주요 기능
- **AI 채팅 인터페이스**: LLM 에이전트와 대화하며 문서 내용 실시간 생성 및 수정.
- **실시간 프리뷰**: 생성된 Markdown 문서의 시각적 확인.
- **편집 가능한 포맷 내보내기**:
  - **DOCX**: Pandoc을 이용한 스타일 시트 기반 워드 파일 생성.
  - **HWPX**: LibreOffice를 이용한 한글 표준 포맷 변환.
  - **PDF**: 가독성이 높은 문서 출력.
- **엔터프라이즈 구조**: `uv`, `pnpm`을 활용한 체계적인 패키지 관리 및 모노레포 구조.

## 온라인 서비스용 아키텍처 (Cloud-Native)
본 프로젝트는 서버에 별도의 소프트웨어(Pandoc, LibreOffice 등)를 설치할 필요가 없는 **컨테이너 기반 아키텍처**를 채택하고 있습니다.

- **변환 엔진**: [Gotenberg](https://gotenberg.dev/) (Docker 기반 오픈소스 엔진)
- **통신 방식**: Stateless REST API

## 사전 요구 사항
- [Docker](https://www.docker.com/) 및 [Docker Compose](https://docs.docker.com/compose/)

## 프로젝트 설치 및 실행 (추천 방식)

### 1. 환경 변수 설정
루트 디렉토리에 `.env` 파일을 생성하고 OpenAI API 키를 입력합니다.
```env
OPENAI_API_KEY=your_openai_api_key_here
```

### 2. 전체 시스템 실행 (Docker Compose)
모든 엔진과 앱을 한 번에 실행합니다.
```bash
docker-compose up --build
```
이 명령어 하나로 **백엔드, 프론트엔드, 문서 변환 엔진**이 모두 구동됩니다.

## 수동 실행 (개발용)
로컬에서 개발 시, Gotenberg만 Docker로 띄우고 나머지는 직접 실행할 수 있습니다.
```bash
# 1. 엔진 실행
docker run -d -p 3000:3000 gotenberg/gotenberg:8

# 2. 백엔드 실행
uv run apps/api/main.py

# 3. 프론트엔드 실행
pnpm dev --prefix apps/web
```

## 기술 스택
- **Frontend**: Next.js 14, Tailwind CSS, Framer Motion, Lucide Icons
- **Backend**: FastAPI, LangChain, OpenAI
- **Engine**: Pandoc, LibreOffice Headless
- **Manager**: uv, pnpm

## 라이선스
MIT License
