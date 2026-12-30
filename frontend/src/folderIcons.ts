import type { Component } from 'vue';
import {
  Archive, Baby, Bell, Bike, Bitcoin, BookOpen, Bookmark, Bot, Brain, BriefcaseBusiness, Building2, Bus, CakeSlice, Calculator, Calendar, Camera, Car, Cat, ChartLine,
  ChefHat, Church, CirclePlay, Clapperboard, ClipboardList, Clock, Cloud, CloudSun, Code, Coffee, Coins, Cpu, CreditCard, Database, Dices, Dog, Download, Dumbbell, Factory,
  FileText, Flag, FlaskConical, Flower2, Folder, Gamepad2, Gift, Globe, Goal, GraduationCap, Hammer, Handshake, HardDrive, Headphones, Heart, Hospital, Hotel, House, Image,
  KeyRound, Landmark, Languages, Laptop, Leaf, Library, Lightbulb, Link, Lock, Mail, MapPin, Medal, MessageCircle, Music, Network, Newspaper, Package, Palette, PartyPopper,
  PawPrint, PenTool, Phone, PiggyBank, Pill, Plane, Play, Printer, Puzzle, Radio, Rocket, Router, Rss, Scale, School, Scissors, Search, Server, Settings, Shield, Shirt,
  ShoppingBag, ShoppingCart, Smartphone, Sofa, Sparkles, Star, Stethoscope, Store, Sun, Tag, Terminal, Ticket, TrainFront, Trophy, Truck, Tv, User, Users, Utensils, Wifi,
  Wine, Wrench, Zap,
} from '@lucide/vue';
import list from './folderIcons.json';

const PICTURES: Record<string, Component> = {
  star: Star, heart: Heart, bookmark: Bookmark, house: House, briefcase: BriefcaseBusiness, building: Building2, code: Code, terminal: Terminal, server: Server,
  database: Database, cloud: Cloud, network: Network, cpu: Cpu, smartphone: Smartphone, laptop: Laptop, game: Gamepad2, news: Newspaper, rss: Rss, chat: MessageCircle,
  mail: Mail, users: Users, user: User, baby: Baby, cart: ShoppingCart, bag: ShoppingBag, gift: Gift, tag: Tag, card: CreditCard, bank: Landmark, savings: PiggyBank,
  coins: Coins, chart: ChartLine, bitcoin: Bitcoin, movie: Clapperboard, tv: Tv, video: CirclePlay, play: Play, music: Music, headphones: Headphones, radio: Radio,
  camera: Camera, image: Image, palette: Palette, pen: PenTool, book: BookOpen, library: Library, study: GraduationCap, language: Languages, school: School,
  science: FlaskConical, calculator: Calculator, travel: Plane, map: MapPin, car: Car, train: TrainFront, bus: Bus, bike: Bike, hotel: Hotel, food: Utensils, coffee: Coffee,
  cake: CakeSlice, wine: Wine, cook: ChefHat, hospital: Hospital, health: Stethoscope, pill: Pill, fitness: Dumbbell, trophy: Trophy, medal: Medal, goal: Goal,
  fashion: Shirt, beauty: Sparkles, hair: Scissors, interior: Sofa, diy: Hammer, tools: Wrench, settings: Settings, lock: Lock, security: Shield, key: KeyRound,
  search: Search, globe: Globe, link: Link, folder: Folder, document: FileText, clipboard: ClipboardList, calendar: Calendar, clock: Clock, download: Download,
  nas: HardDrive, printer: Printer, wifi: Wifi, router: Router, bot: Bot, brain: Brain, idea: Lightbulb, rocket: Rocket, sun: Sun, weather: CloudSun, nature: Leaf,
  flower: Flower2, dog: Dog, cat: Cat, pet: PawPrint, church: Church, law: Scale, phone: Phone, ticket: Ticket, party: PartyPopper, hobby: Puzzle, dice: Dices,
  archive: Archive, package: Package, truck: Truck, factory: Factory, store: Store, people: Handshake, flag: Flag, bell: Bell, zap: Zap,
};

/** 폴더에 붙이는 그림. folderIcons.json의 한 줄은 [저장하는 이름, "한국어|영어|카테고리 이름에 나올 만한 말…"] */
export interface FolderPicture { key: string; ko: string; en: string; words: string[]; picture: Component }
export const LIBRARY: FolderPicture[] = (list as [string, string][]).map(([key, names]) => {
  const [ko, en] = names.split('|') as [string, string];
  return { key, ko, en, words: names.toLowerCase().split('|'), picture: PICTURES[key]! };
});
const byKey = new Map(LIBRARY.map((one) => [one.key, one]));
export const pictureOf = (icon?: string) => (icon ? byKey.get(icon) : undefined);
/** 올린 그림의 주소 */
export const imageUrl = (icon?: string) => (icon?.startsWith('img:') ? `/api/v1/favicons/custom/${icon.slice(4)}.png` : '');

/** 카테고리 이름에 어울리는 그림. 이름과 같은 말, 긴 말이 앞에 온다. */
export function fitting(name: string): FolderPicture[] {
  const text = name.trim().toLowerCase();
  const parts = text.split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  // 한두 글자는 다른 낱말의 일부로 자주 나오므로 낱말 전체나 앞부분이 같을 때만 본다.
  const score = (word: string) => (word === text ? 100 : parts.includes(word) ? 50 + word.length : word.length > 1 && (/^[a-z]/.test(word) ? word.length > 3 && text.includes(word) : parts.some((part) => part.startsWith(word) || (word.length > 2 && part.includes(word)))) ? word.length : 0);
  return LIBRARY.map((one) => ({ one, at: Math.max(...one.words.map(score)) })).filter((x) => x.at > 0).sort((a, b) => b.at - a.at).map((x) => x.one).slice(0, 6);
}
