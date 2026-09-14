# Decision Log

이 저장소의 제품·구현·문서 권위 결정만 적는다. HQ 회사 운영 로그가 아니다.

형식: 날짜, 결정, 이유, 근거, 아직 열린 것.

## 2026-09-15 — 저장소를 `miyeonsi`로 두고 문서 허브를 연다

- **결정:** GitHub `aheyabaraya/miyeonsi` (private)가 이 게임의 문서·이후 구현 소유 저장소다.
- **이유:** 폴더 이름 그대로 올리라는 요청. 기획 원본을 모아 가며 만든다.
- **근거:** 로컬 경로 `/Users/yuminseog/aheyabaraya_hq_root/miyeonsi`, 원격 `https://github.com/aheyabaraya/miyeonsi`
- **열림:** 엔진, 공개 여부, 스토어 페이지 이름

## 2026-09-15 — 문서 체계는 AHEYA 방법을 따르고 내용은 가져오지 않는다

- **결정:** 허브(`docs/README`, `CORE`, `INDEX`) + 원본 보존 + 권위 순서 + 내부 번호 파일 + 결정 로그 + 핸드오프를 쓴다. AHEYA 제품·Trust·역할·하니스 파일은 복사하지 않는다.
- **이유:** 문서 모아 가며 개발하던 큰 맥락은 같고, 이 레포는 게임이다.
- **근거:** 아카이브된 AHEYA `docs` 허브, `DOC_GOVERNANCE`, working method 5단계. 이 저장소 `AGENTS.md`.
- **열림:** 구현 폴더 레이아웃은 엔진이 정해진 뒤

## 2026-09-15 — 첫 기획 원본을 정본으로 받는다

- **결정:** `docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf`를 현재 기획 정본으로 둔다. 작업 인덱스는 `docs/internal/10-design-proposal-index.md`다. 인덱스는 원본을 대체하지 않는다.
- **이유:** 제작자 공동기획자 기획서 20쪽이 들어온 유일한 게임 문서다.
- **근거:** 해시 `1345726471fd2dfc49a78f34400eedc95307e993958ec60ad6259e79327aa548`, [sources/MANIFEST.md](../sources/MANIFEST.md)
- **열림:** `캠퍼스로망` vs `두근두근 새내기` 스토어 제목. 나인기 눈 색. 16명 히로인 시트. 14쪽 색표 전 칸 이관
