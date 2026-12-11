-- 0003_thumbnail_url_clear.sql — foods의 사진 주소·출처 50개를 모두 비운다.
-- 0002 다음에 한 번만 실행한다.
-- AI Hub 사진 37장: 이용정책상 AI 학습용으로만 쓸 수 있고 국외 반출에는 별도 합의가 필요하다(하정운 결정, 2026-12-08).
-- Wikimedia 사진 13장: 공개할 수 있지만 13개만 사진이 나오면 화면이 들쭉날쭉해져 함께 비운다(하정운 결정, 2026-12-11).
-- 웹은 값이 NULL일 때 이름 첫 글자를 보여 준다. 빈 문자열('')로 바꾸지 않는다.
update foods
set thumbnail_url = null,
    thumbnail_attribution = null;
