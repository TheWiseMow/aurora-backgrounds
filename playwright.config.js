const {defineConfig}=require('@playwright/test');
module.exports=defineConfig({testDir:'./tests',workers:1,use:{headless:true,launchOptions:{...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{}),args:process.env.CI?['--enable-unsafe-swiftshader']:[]}},reporter:'list'});
