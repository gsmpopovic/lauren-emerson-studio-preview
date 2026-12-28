import {defineConfig} from 'astro/config';
export default defineConfig({output:'static',site:process.env.SITE_URL||'https://www.laurenemerson.studio',base:process.env.BASE_PATH||'/',trailingSlash:'always'});
