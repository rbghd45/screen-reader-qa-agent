# 테스트 케이스 추적표

`python -m tools.tc_matrix`로 테스트 코드에서 자동 생성한 표입니다.

| TC ID | 영역 | 자동화 테스트 | 상태 | 비고 |
| --- | --- | --- | --- | --- |
| TC-A11Y-001 | 접근성 | `tests/a11y/test_accessibility.py::test_main_page_has_no_blocking_violations` | 자동화 |  |
| TC-A11Y-002 | 접근성 | `tests/a11y/test_accessibility.py::test_apply_dialog_has_no_blocking_violations` | 알려진 결함 (BUG-002) |  |
| TC-A11Y-004 | 접근성 | `tests/a11y/test_accessibility.py::test_result_count_is_announced` | 자동화 | 검색 결과 건수는 aria-live 영역에 바뀌어야 스크린리더가 읽어 준다. |
| TC-A11Y-005 | 접근성 | `tests/a11y/test_accessibility.py::test_apply_buttons_say_which_job` | 자동화 | 같은 '지원하기' 버튼이 여러 개라도 어떤 공고인지 구분되어 읽혀야 한다. |
| TC-A11Y-006 | 접근성 | `tests/a11y/test_accessibility.py::test_validation_errors_are_alerts` | 자동화 |  |
| TC-API-APP-001 | API | `tests/api/test_applications_api.py::test_create_application` | 자동화 |  |
| TC-API-APP-002 | API | `tests/api/test_applications_api.py::test_invalid_field_returns_400_with_field_error` | 자동화 |  |
| TC-API-APP-003 | API | `tests/api/test_applications_api.py::test_duplicate_application_returns_409` | 자동화 |  |
| TC-API-APP-004 | API | `tests/api/test_applications_api.py::test_broken_json_returns_400` | 자동화 |  |
| TC-API-JOB-001 | API | `tests/api/test_jobs_api.py::test_list_jobs_matches_schema` | 자동화 |  |
| TC-API-JOB-002 | API | `tests/api/test_jobs_api.py::test_filter_by_category` | 자동화 |  |
| TC-API-JOB-003 | API | `tests/api/test_jobs_api.py::test_get_single_job` | 자동화 |  |
| TC-API-JOB-004 | API | `tests/api/test_jobs_api.py::test_missing_job_returns_404` | 자동화 |  |
| TC-API-JOB-005 | API | `tests/api/test_jobs_api.py::test_search_query_is_trimmed` | 알려진 결함 (BUG-001) |  |
| TC-API-LOGIN-001 | API | `tests/api/test_applications_api.py::test_login_api` | 자동화 |  |
| TC-APPLY-001 | 지원서 (E2E) | `tests/e2e/test_apply.py::test_apply_happy_path` | 자동화 |  |
| TC-APPLY-002 | 지원서 (E2E) | `tests/e2e/test_apply.py::test_apply_validation` | 자동화 |  |
| TC-APPLY-003 | 지원서 (E2E) | `tests/e2e/test_apply.py::test_apply_duplicate_is_blocked` | 자동화 | 화면에서는 지원 완료로 막고, 새로고침 뒤 같은 이메일로 다시 내도 서버가 막는다. |
| TC-APPLY-004 | 지원서 (E2E) | `tests/e2e/test_apply.py::test_apply_with_keyboard_only` | 자동화 | 마우스 없이 Tab/Enter/Space만으로 지원을 끝낼 수 있어야 한다 (키보드 접근성). |
| TC-LOGIN-001 | 로그인 (E2E) | `tests/e2e/test_login.py::test_login_success_shows_welcome` | 자동화 |  |
| TC-LOGIN-002 | 로그인 (E2E) | `tests/e2e/test_login.py::test_login_failure_messages` | 자동화 |  |
| TC-LOGIN-003 | 로그인 (E2E) | `tests/e2e/test_login.py::test_login_email_with_spaces_is_trimmed` | 자동화 | 사용자가 복사/붙여넣기로 공백이 섞인 이메일을 넣어도 로그인되어야 한다. |
| TC-MOBILE-001 | 모바일 (E2E) | `tests/e2e/test_responsive.py::test_cards_stack_in_one_column` | 자동화 |  |
| TC-MOBILE-003 | 모바일 (E2E) | `tests/e2e/test_responsive.py::test_apply_dialog_fits_screen` | 자동화 |  |
| TC-SEARCH-001 | 검색 (E2E) | `tests/e2e/test_search.py::test_search_result_count` | 자동화 |  |
| TC-SEARCH-002 | 검색 (E2E) | `tests/e2e/test_search.py::test_search_no_result_message` | 자동화 |  |
| TC-SEARCH-004 | 검색 (E2E) | `tests/e2e/test_search.py::test_search_trims_whitespace` | 알려진 결함 (BUG-001) |  |
| TC-SR-01 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_current_version` | 자동화 | 현재 버전에서 스크린리더 과제 수행 (막히는 과제는 버그 리포트와 연결) |
| TC-SR-01 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_fixed_version` | 자동화 | 수정 버전에서 같은 과제가 예산 안에 끝나는지 확인 |
| TC-SR-02 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_current_version` | 알려진 결함 (BUG-003) | 현재 버전에서 스크린리더 과제 수행 (막히는 과제는 버그 리포트와 연결) |
| TC-SR-02 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_fixed_version` | 자동화 | 수정 버전에서 같은 과제가 예산 안에 끝나는지 확인 |
| TC-SR-03 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_current_version` | 알려진 결함 (BUG-004) | 현재 버전에서 스크린리더 과제 수행 (막히는 과제는 버그 리포트와 연결) |
| TC-SR-03 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_fixed_version` | 자동화 | 수정 버전에서 같은 과제가 예산 안에 끝나는지 확인 |
| TC-SR-04 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_current_version` | 알려진 결함 (BUG-002) | 현재 버전에서 스크린리더 과제 수행 (막히는 과제는 버그 리포트와 연결) |
| TC-SR-04 | 스크린리더 과제 | `tests/sr/test_screen_reader_tasks.py::test_task_on_fixed_version` | 자동화 | 수정 버전에서 같은 과제가 예산 안에 끝나는지 확인 |
| TC-VOC-001 | VOC 리포트 도구 | `tests/tools/test_voc_report.py::test_classify` | 자동화 |  |
| TC-VOC-002 | VOC 리포트 도구 | `tests/tools/test_voc_report.py::test_defect_suspect` | 자동화 |  |
| TC-VOC-003 | VOC 리포트 도구 | `tests/tools/test_voc_report.py::test_report_shows_week_over_week_change` | 자동화 |  |
