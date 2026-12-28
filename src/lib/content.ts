import YAML from 'yaml';
export type Artwork={image:string;alt:string;caption?:string};
export type Collection={title:string;slug:string;order:number;cover:string;coverAlt:string;description?:string;gallery:Artwork[]};
const docs=import.meta.glob('../../content/**/*.yml',{query:'?raw',import:'default',eager:true}) as Record<string,string>;
export const settings=YAML.parse(docs['../../content/settings.yml']);
export const about=YAML.parse(docs['../../content/about.yml']);
export const collections=Object.entries(docs).filter(([n])=>n.includes('/collections/')).map(([,v])=>YAML.parse(v) as Collection).sort((a,b)=>a.order-b.order||a.title.localeCompare(b.title));
export function url(p='/'){return /^https?:\/\//i.test(p)||/^mailto:/i.test(p)?p:import.meta.env.BASE_URL.replace(/\/$/,'')+'/'+p.replace(/^\/+/, '');}
export function safeExternal(p?:string){return p&&/^https?:\/\//i.test(p)?p:undefined;}
