import type { Component } from 'vue';

export interface Theme {
  /** 소문자, 숫자, 빼기만. 계정에 이 값이 저장되므로 나중에 바꾸지 않는다. */
  id: string;
  name: string;
  /** 프로필 메뉴에서 이 테마를 고르는 단추 */
  icon: Component;
  /** 설정 화면에 보이는 순서 */
  order: number;
  scheme: 'light' | 'dark';
  /** 위쪽 막대. 색을 여러 개 적으면 이어지는 그라데이션이 된다. 글자는 흰색이다. */
  bar: [string, ...string[]];
  /** 카드 뒤의 바탕. 여러 개 적으면 그라데이션이 된다. */
  page: [string, ...string[]];
  /** 카드 아래로 카테고리 색이 비친다. */
  glow?: boolean;
  colors: {
    /** 카드와 대화상자 */ bg: string;
    /** 카드 머리, 보조 버튼, 마우스를 올린 줄 */ soft: string;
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
