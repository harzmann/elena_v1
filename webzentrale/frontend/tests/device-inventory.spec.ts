// Copyright (c) 2026 Jörg Harzmann. Inventory joins, combined filters, honest unknown interfaces and deterministic sorting.
import {test,expect} from '@playwright/test';
import {filterInventory,initialInventoryFilters,inventoryRows} from '../src/deviceInventory';
import type {Asset,Customer,Device} from '../src/api';
const customers=[{id:'a',name:'Alpha'},{id:'b',name:'Beta',archived_at:'2026-01-01'}] as Customer[];
const assets=[{id:'aa',customer_id:'a',name:'Tower'},{id:'bb',customer_id:'b',name:'Depot',archived_at:'2026-01-01'}] as Asset[];
const make=(id:string,values:Partial<Device>)=>({id,asset_id:'aa',name:id,kind:'elena',online:true,check_calls_enabled:true,check_overdue:false,check_due_at:'2027-01-01',analytics_primary:true,enabled:true,...values}) as Device;
const devices=[make('Lift 10',{manufacturer:'ELENA',model:'Pro',serial_number:'SN-123',data_interface:'modbus_tcp',voice_interfaces:['p100','sip'],last_seen:'2026-12-16T10:00:00Z'}),make('Lift 2',{asset_id:'bb',model:'missing',serial_number:'sn-124',data_interface:null,voice_interfaces:[],archived_at:'2026-01-01',check_overdue:true,last_seen:'2026-12-16T11:00:00Z'}),make('Pico',{kind:'pico',online:false,voice_interfaces:undefined,model:'',check_calls_enabled:false,enabled:false})];
const rows=inventoryRows(devices,assets,customers);

test('Inventory combines customer, asset, partial serial, model, interface and keyword filters',()=>{
 const result=filterInventory(rows,{...initialInventoryFilters(),search:'alpha sn-12 MODBUS',customer:'a',asset:'aa',serial:'n-12',model:'value:Pro',dataInterface:'value:modbus_tcp',phone:'p100',archive:'active'});
 expect(result.map(r=>r.device.id)).toEqual(['Lift 10']);
 expect(filterInventory(rows,{...initialInventoryFilters(),customer:'a',asset:'bb'})).toHaveLength(0);
 expect(filterInventory(rows,{...initialInventoryFilters(),search:'beta tower'})).toHaveLength(0);
});

test('Archive filtering leaves monitoring status intact and includes archived parents',()=>{
 const result=filterInventory(rows,{...initialInventoryFilters(),archive:'archived',checks:'overdue'});
 expect(result.map(r=>r.device.id)).toEqual(['Lift 2']);
 expect(result[0].device.check_calls_enabled).toBe(true);
 expect(result[0].customer.archived_at).toBeTruthy();
 expect(result[0].asset.archived_at).toBeTruthy();
 expect(filterInventory(rows,{...initialInventoryFilters(),checks:'overdue'})).toHaveLength(1);
});

test('Missing interfaces and fields remain distinct from configured-none and literal missing values',()=>{
 expect(filterInventory(rows,{...initialInventoryFilters(),model:'missing'}).map(r=>r.device.id)).toEqual(['Pico']);
 expect(filterInventory(rows,{...initialInventoryFilters(),model:'value:missing'}).map(r=>r.device.id)).toEqual(['Lift 2']);
 expect(filterInventory(rows,{...initialInventoryFilters(),phone:'none'}).map(r=>r.device.id)).toEqual(['Lift 2']);
 expect(filterInventory(rows,{...initialInventoryFilters(),phone:'missing'}).map(r=>r.device.id)).toEqual(['Pico']);
 expect(filterInventory(rows,{...initialInventoryFilters(),dataInterface:'missing'})).toHaveLength(2);
 expect(filterInventory(rows,{...initialInventoryFilters(),access:'disabled',telemetry:'missing',checks:'disabled'}).map(r=>r.device.id)).toEqual(['Pico']);
});

test('Inventory does not mutate live data, sorts naturally and excludes unresolved ownership',()=>{
 const before=JSON.stringify(devices);
 expect(filterInventory(rows,initialInventoryFilters()).map(r=>r.device.id)).toEqual(['Lift 2','Lift 10','Pico']);
 expect(filterInventory(rows,{...initialInventoryFilters(),sort:'latest'}).map(r=>r.device.id)).toEqual(['Lift 2','Lift 10','Pico']);
 expect(inventoryRows([...devices,make('orphan',{asset_id:'foreign'})],assets,customers)).toHaveLength(3);
 expect(JSON.stringify(devices)).toBe(before);
});
