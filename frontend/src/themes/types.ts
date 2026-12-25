export interface Theme {
  /** 소문자, 숫자, 빼기만. 계정에 이 값이 저장되므로 나중에 바꾸지 않는다. */
  id: string;
  name: string;
  /** 설정 화면에 보이는 순서 */
  order: number;
  scheme: 'light' | 'dark';
  colors: {
    /** 바탕 */ bg: string;
    /** 검색창, 보조 버튼, 마우스를 올린 줄 */ soft: string;
    /** 본문 글자 */ ink: string;
    /** 보조 글자 */ muted: string;
    /** 구분선 */ line: string;
    /** 주 버튼 */ accent: string;
    /** 주 버튼 위의 글자 */ on: string;
    /** 오류, 장애 */ bad: string;
    /** 주의, 제한 */ warn: string;
    /** 대화상자 뒤 가림막 */ shade: string;
  };
}
